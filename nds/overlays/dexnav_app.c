#include "dexnav_common.h"
#include "dexnav_egg_table.h"
#include "mega_dex_table.h"

/* ============================================================================
 * Full-Screen DexNav App (a/2/9/6[58] "DXNV", loaded at 0x021998C0, max 0x4BF20)
 * Backported from 3DS Boundless Black 2 native Pokédex + Habitat UI redesign.
 *
 * Top Screen (Sub Engine, 256x192) — Authentic BW2 Pokédex Detail:
 *   - Sub BG7 (prio 3): ARCID_POKEDEX_GRA[0x20] scrolling crimson grid (pal 0)
 *   - Sub BG6 (prio 2): ARCID_POKEDEX_GRA[0x29] metallic stage + white data card
 *                       + charcoal header & footer with yellow /// accents (pals 0..1)
 *   - Sub BG4 (prio 0): Full-screen transparent BmpWindow (pal 15 = ARCID_FONT[5])
 *   - Sub OBJ:
 *       * Full-size 96x96 Pokémon Front Sprite (silhouetted when unseen)
 *       * Official Pokémon Footprint (ARCID_POKEMON_FOOTPRINT)
 *       * Full-color Gen 5 + Fairy Type Badges (AppMenuCommon)
 *       * Official Caught Poké Ball mark (ARCID_POKEDEX_GRA)
 *       * Official Shiny Star icon (AppMenuCommon MarkingIcon seq 12)
 *
 * Bottom Screen (Main Engine, Touch) — Authentic BW2 Pokédex Habitat List:
 *   - Main BG3 (prio 3): ARCID_POKEDEX_GRA[115] scrolling red/orange grid (pals 0,1,4)
 *   - Main BG2 (prio 2): ARCID_POKEDEX_GRA[128] official 5x4 Habitat List card
 *                        (Land pal 49 / Water pal 50 + BlinkPaletteAnim cursor)
 *   - Main BG1 (prio 1): Official 32x32 2-frame Pokémon icons (pals 5..8)
 *                        + Official AppMenuCommon glossy bottom bar (pal 14)
 *   - Main BG0 (prio 0): Top white banner BmpWindow (pal 15 = ARCID_FONT[5])
 *                        + Official AppTaskMenuWindow "Search" button (pals 2..3)
 *   - Main OBJ:
 *       * Official Land & Water Habitat Tabs (seq 16/19 & 17/20)
 *       * Official Caught Poké Ball & Seen marks per cell (seq 9 & 10)
 *       * Official Habitat Complete Stamp (seq 27) when all habitat species caught
 *       * Official AppMenuCommon Return [U] TouchBar button (x=232, y=168)
 * ============================================================================ */

#define DEXNAV_APP_HEAP      HEAPID_TRAINER_CARD
#define DEXNAV_APP_HEAP_SIZE 0x80000u
#define DEXNAV_HAB_MAX_SLOTS 20u

enum {
    DEXNAV_SEQ_FADE_IN,
    DEXNAV_SEQ_MAIN,
    DEXNAV_SEQ_FLASH_SEARCH,
    DEXNAV_SEQ_FLASH_BACK,
    DEXNAV_SEQ_FADE_OUT,
};

typedef struct {
    void *gsys;
    void *game_data;
    Bb2DexNavState *dn_state;
    u8   *dexnav_buf;
    HeapID heap_id;
    u32   seq;
    u32   anim_tick;
    u32   anim_frame;
    u32   scroll_tick;
    u32   alert_timer;
    char  alert_text[48];

    u16   zone_id;
    u32   entry_count;
    u32   land_count;
    u32   water_count;
    Bb2DexNavZoneEntry entries[BB2_DEXNAV_MAX_ZONE_SPECIES];

    /* Active habitat tab: 0 = Land (mode 1), 1 = Water (mode 2) */
    u8    active_tab;
    u32   tab_count;
    u32   tab_entries[DEXNAV_HAB_MAX_SLOTS];
    s32   cursor;
    s32   prev_cursor;
    s32   top_loaded_entry;

    void *icon_arc;
    void *pkmgra_arc;
    void *footprint_arc;
    void *footprint_form_arc;
    void *font;
    void *str_buf;
    void *print_queue;
    void *vblank_tcb;
    void *cell_blink;

    /* Main BG0 windows & AppTaskMenu "Search" button */
    void *bot_banner_win;
    void *task_res;
    AppTaskMenuItem search_item;
    void *search_btn;

    /* Sub BG4 full-screen transparent text window */
    void *top_text_win;

    /* CellActorSystem unit */
    void *obj_unit;

    /* Main OBJ: Habitat marks/tabs/stamp + TouchBar Return [U] button */
    u32   hab_pal;
    u32   hab_chars;
    u32   hab_cell;
    void *mark_actors[DEXNAV_HAB_MAX_SLOTS];
    void *tab_land_actor;
    void *tab_water_actor;
    void *stamp_actor;

    u32   bar_pal;
    u32   bar_chars;
    u32   bar_cell;
    void *return_btn;

    /* Sub OBJ: 96x96 Pokémon front sprite */
    u32   sprite_pal;
    u32   sprite_chars;
    u32   sprite_cell;
    void *sprite_actor;

    /* Sub OBJ: Official Pokémon Footprint */
    u32   fp_pal;
    u32   fp_cell_old;
    u32   fp_cell_new;
    u32   fp_chars;
    void *fp_actor;

    /* Sub OBJ: Official Gen 5 + Fairy Type Icons */
    u32   type_pal;
    u32   type_cell;
    u32   type_chars[2];
    void *type_actors[2];
    u8    loaded_types[2];

    /* Sub OBJ: Official Shiny Star + Caught Poké Ball on top card */
    u32   mark_sub_pal;
    u32   mark_sub_chars;
    u32   mark_sub_cell;
    void *shiny_star_actor;

    u32   top_hab_pal;
    u32   top_hab_chars;
    u32   top_hab_cell;
    void *top_ball_actor;
} DexNavAppWork;

static DexNavAppWork *s_app = NULL;

static const BGSystemVRAMConfig kDexNavVRAMConfig = {
    GX_VRAM_BG_128_A,  GX_VRAM_BGEXTPLTT_NONE,  GX_VRAM_SUB_BG_128_C,        GX_VRAM_SUB_BGEXTPLTT_NONE,
    GX_VRAM_OBJ_128_B, GX_VRAM_OBJEXTPLTT_NONE, GX_VRAM_SUB_OBJ_128_D,       GX_VRAM_SUB_OBJEXTPLTT_NONE,
    GX_VRAM_TEX_NONE,  GX_VRAM_TEXPLTT_NONE,    GX_OBJVRAMMODE_CHAR_1D_128K, GX_OBJVRAMMODE_CHAR_1D_128K,
};

/* ============================================================================
 * Pokédex Display Number, Entry Message ID & Egg Move Table Helpers
 * ============================================================================ */

static inline bool bb2_dex_is_ext_species(u16 sp) {
    return (sp >= 710u && sp <= 1085u);
}

static u16 bb2_dex_get_display_number(u16 species) {
    if (bb2_dex_is_ext_species(species)) {
        const u16 *tbl = (const u16 *)BB2_AL4_EXT_DISP_NUM_TABLE;
        return (u16)(tbl[species - 710u] & 0x3FFFu);
    }
    return species;
}

typedef struct {
    u16 species;
    u8  formStart;
    u8  formCount;
    u8  slotBase;
} Bb2DexFormRun;

static const Bb2DexFormRun kBb2DexFormRuns[84] = {
    {  19, 1,  1,   0 }, {  20, 1,  1,   1 }, {  25, 1, 14,   2 }, {  26, 1,  1,  16 },
    {  27, 1,  1,  17 }, {  28, 1,  1,  18 }, {  37, 1,  1,  19 }, {  38, 1,  1,  20 },
    {  50, 1,  1,  21 }, {  51, 1,  1,  22 }, {  52, 1,  2,  23 }, {  53, 1,  1,  25 },
    {  58, 1,  1,  26 }, {  59, 1,  1,  27 }, {  74, 1,  1,  28 }, {  75, 1,  1,  29 },
    {  76, 1,  1,  30 }, {  77, 1,  1,  31 }, {  78, 1,  1,  32 }, {  79, 1,  1,  33 },
    {  80, 1,  1,  34 }, {  83, 1,  1,  35 }, {  88, 1,  1,  36 }, {  89, 1,  1,  37 },
    { 100, 1,  1,  38 }, { 101, 1,  1,  39 }, { 103, 1,  1,  40 }, { 105, 1,  1,  41 },
    { 110, 1,  1,  42 }, { 122, 1,  1,  43 }, { 128, 1,  3,  44 }, { 144, 1,  1,  47 },
    { 145, 1,  1,  48 }, { 146, 1,  1,  49 }, { 157, 1,  1,  50 }, { 194, 1,  1,  51 },
    { 199, 1,  1,  52 }, { 211, 1,  1,  53 }, { 215, 1,  1,  54 }, { 222, 1,  1,  55 },
    { 263, 1,  1,  56 }, { 264, 1,  1,  57 }, { 483, 1,  1,  58 }, { 484, 1,  1,  59 },
    { 493, 17, 1,  60 }, { 503, 1,  1,  61 }, { 549, 1,  1,  62 }, { 550, 2,  1,  63 },
    { 554, 1,  1,  64 }, { 555, 2,  1,  65 }, { 562, 1,  1,  66 }, { 570, 1,  1,  67 },
    { 571, 1,  1,  68 }, { 618, 1,  1,  69 }, { 628, 1,  1,  70 },
    { 712, 2,  1,  71 }, { 716, 1,  4,  72 }, { 717, 1,  5,  76 }, { 718, 1,  4,  81 },
    { 723, 1,  1,  85 }, { 724, 1,  2,  86 }, { 761, 1,  1,  88 }, { 830, 1,  1,  89 },
    { 868, 1,  1,  90 }, { 875, 1,  1,  91 }, { 876, 1,  1,  92 }, { 877, 1,  1,  93 },
    { 885, 1, 19,  94 }, { 928, 1,  7, 113 }, { 929, 1,  3, 120 }, { 930, 1,  3, 123 },
    { 941, 1,  2, 126 }, { 951, 1,  1, 128 }, { 958, 1,  1, 129 }, { 962, 1,  1, 130 },
    { 970, 1, 17, 131 }, { 975, 1,  1, 148 }, {1008, 1,  3, 149 }, {1011, 1,  1, 152 },
    {1030, 1,  1, 153 }, {1048, 1,  2, 154 }, {1051, 1,  3, 156 }, {1054, 1,  2, 159 },
    {1065, 1,  1, 161 },
};

static u32 bb2_dex_entry_msg_id(u16 species, u8 form) {
    if (species == 0u) return 0u;
    if (form > 0u && species < 2048u && form < 16u) {
        u16 key = (u16)(((u32)species << 4) | (u32)form);
        for (u32 i = 0u; i < MEGA_DEX_COUNT; i++) {
            if (kMegaDexEntries[i] == key) {
                return (u32)(MEGA_DEX_BASE_MSG_ID + i);
            }
        }
    }
    for (u32 i = 0u; i < 84u; i++) {
        if (kBb2DexFormRuns[i].species == species) {
            if (form >= kBb2DexFormRuns[i].formStart &&
                form < (u16)(kBb2DexFormRuns[i].formStart + kBb2DexFormRuns[i].formCount)) {
                return (u32)(1109u + (u32)kBb2DexFormRuns[i].slotBase + (u32)(form - kBb2DexFormRuns[i].formStart));
            }
            break;
        }
    }
    if (bb2_dex_is_ext_species(species)) {
        return (u32)species + 23u;
    }
    return (u32)species;
}

static bool draw_pokedex_entry(void *bmp, void *font, s16 x, s16 y,
                               u16 species, u8 form, u16 color, HeapID heap_id) {
    void *md = FN_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_POKEDEX_ENTRIES, heap_id);
    if (md == NULL) return false;
    u32 msg_id = bb2_dex_entry_msg_id(species, form);
    bool drawn = false;
    if (msg_id > 0u && msg_id < FN_MessageDataGetLineCount(md)) {
        void *entry_sb = FN_MessageDataLoadStringBufferNew(md, msg_id);
        if (entry_sb != NULL) {
            if (FN_FontGetBlockWidth(entry_sb, font, 0u) > 0u) {
                FN_TextRendererDrawToBitmapEx(bmp, x, y, entry_sb, font, color);
                drawn = true;
            }
            FN_StringBufFree(entry_sb);
        }
    }
    FN_MessageDataFree(md);
    return drawn;
}

static u16 lookup_egg_move_file(u16 species, u8 form) {
    for (u32 i = 0u; i < DEXNAV_EGG_FORM_COUNT; i++) {
        if (kDexNavEggFormTable[i].species == species && kDexNavEggFormTable[i].form == form) {
            return kDexNavEggFormTable[i].file_id;
        }
    }
    if (species < DEXNAV_EGG_SPECIES_COUNT) {
        return kDexNavEggSpeciesTable[species];
    }
    return 0u;
}

static u32 dexnav_get_footprint_form_file(u32 species, u32 form) {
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
 * Zone Encounter Scanner (direct EventData + 0x38, zero OV12 dependency)
 * ============================================================================ */

static void scan_slot_group(const WildEncounterSlot *slots, u32 count, u8 mode,
                            void *dex, Bb2DexNavZoneEntry *out, u32 *out_count, u32 max_entries) {
    for (u32 i = 0u; i < count; i++) {
        u16 sp = slots[i].species;
        u8  fm = (u8)slots[i].form;
        u8  lo = slots[i].minLevel;
        u8  hi = slots[i].maxLevel;
        if (sp == 0u) continue;
        if (fm == WILD_ENCOUNTER_FORM_RANDOM) fm = 0u;

        bool found = false;
        for (u32 j = 0u; j < *out_count; j++) {
            if (out[j].species == sp && out[j].form == fm && out[j].mode == mode) {
                if (lo < out[j].min_lv) out[j].min_lv = lo;
                if (hi > out[j].max_lv) out[j].max_lv = hi;
                found = true;
                break;
            }
        }
        if (!found && *out_count < max_entries) {
            Bb2DexNavZoneEntry *e = &out[(*out_count)++];
            e->species = sp;
            e->form    = fm;
            e->mode    = mode;
            e->min_lv  = lo;
            e->max_lv  = hi;
            e->caught  = (dex != NULL && FN_PokemonDex_IsCaught(dex, sp)) ? 1u : 0u;
            e->seen    = (dex != NULL && FN_PokemonDex_IsSeen(dex, sp)) ? 1u : 0u;
        }
    }
}

static u32 collect_zone_species(void *game_data, Bb2DexNavZoneEntry *out, u32 max_entries) {
    u32 count = 0u;
    if (game_data == NULL || out == NULL || max_entries == 0u) return 0u;
    u8 *ev_data = (u8 *)FN_GameData_GetEventData(game_data);
    if (ev_data == NULL) return 0u;
    const EncounterData *enc = (const EncounterData *)(ev_data + 0x38u);
    if (!enc->fishingEnable) return 0u;

    void *dex = FN_GameData_GetPokedex(game_data);
    if (enc->userData[ENCTYPE_GRASS] != 0u)         scan_slot_group(enc->grass, 12u, 1u, dex, out, &count, max_entries);
    if (enc->userData[ENCTYPE_GRASS_RARE] != 0u)    scan_slot_group(enc->grassRare, 12u, 1u, dex, out, &count, max_entries);
    if (enc->userData[ENCTYPE_GRASS_SHAKING] != 0u) scan_slot_group(enc->grassShaking, 12u, 1u, dex, out, &count, max_entries);
    if (enc->userData[ENCTYPE_SURF] != 0u)          scan_slot_group(enc->surf, 5u, 2u, dex, out, &count, max_entries);
    if (enc->userData[ENCTYPE_SURF_RARE] != 0u)     scan_slot_group(enc->surfRare, 5u, 2u, dex, out, &count, max_entries);
    return count;
}

static u8 get_icon_palette_for_entry(const Bb2DexNavZoneEntry *e, u8 base_pal, u8 sil_pal) {
    if (!e->caught && !e->seen) return sil_pal;
    u8 p = FN_PokemonIcon_GetPalette(e->species, e->form, 0u, FALSE);
    if (p > 2u) p = 0u;
    return (u8)(base_pal + p);
}

/* ============================================================================
 * DexNav Full-Screen App Internals
 * ============================================================================ */

static void dexnav_app_vblank(void *tcb, void *data) {
    (void)tcb;
    (void)data;
    FN_BGSystemUpdate();
    FN_CellActorSystem_VBlank();
}

static const Bb2DexNavZoneEntry *dexnav_app_current_entry(const DexNavAppWork *w) {
    if (w->tab_count == 0u || w->cursor < 0 || (u32)w->cursor >= w->tab_count) {
        return NULL;
    }
    return &w->entries[w->tab_entries[w->cursor]];
}

static void dexnav_app_free_top_sprite(DexNavAppWork *w) {
    if (w->sprite_actor != NULL) { FN_CellActor_Delete(w->sprite_actor); w->sprite_actor = NULL; }
    if (w->sprite_pal != 0u)     { FN_CellActorSystem_FreePltt(w->sprite_pal); w->sprite_pal = 0u; }
    if (w->sprite_chars != 0u)   { FN_CellActorSystem_FreeChars(w->sprite_chars); w->sprite_chars = 0u; }
    if (w->sprite_cell != 0u)    { FN_CellActorSystem_FreeCellAnims(w->sprite_cell); w->sprite_cell = 0u; }
}

static void dexnav_app_free_top_footprint(DexNavAppWork *w) {
    if (w->fp_actor != NULL) { FN_CellActor_Delete(w->fp_actor); w->fp_actor = NULL; }
    if (w->fp_chars != 0u)   { FN_CellActorSystem_FreeChars(w->fp_chars); w->fp_chars = 0u; }
}

static void dexnav_app_load_top_sprite_and_fp(DexNavAppWork *w, const Bb2DexNavZoneEntry *e) {
    dexnav_app_free_top_sprite(w);
    dexnav_app_free_top_footprint(w);
    if (e == NULL || w->pkmgra_arc == NULL || w->obj_unit == NULL) return;

    w->sprite_chars = FN_PokemonGraphic_LoadCellActorChars(
        w->pkmgra_arc, e->species, e->form, 0u, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, 0u, CELL_ACTOR_VRAM_SUB, w->heap_id);
    w->sprite_pal = FN_PokemonGraphic_LoadCellActorPltt(
        w->pkmgra_arc, e->species, e->form, 0u, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, CELL_ACTOR_VRAM_SUB, 0u, w->heap_id);
    w->sprite_cell = FN_PokemonGraphic_LoadCellActorAnims(
        e->species, e->form, 0u, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, 2u, CELL_ACTOR_VRAM_SUB, w->heap_id);

    if (!e->caught && !e->seen) {
        /* Static const lives in Main RAM (.rodata); NDS DMA cannot read DTCM stack! */
        static const u16 kTopSilPal[16] = {
            0u,
            RGB555(36, 40, 48), RGB555(36, 40, 48), RGB555(36, 40, 48),
            RGB555(36, 40, 48), RGB555(36, 40, 48), RGB555(36, 40, 48),
            RGB555(36, 40, 48), RGB555(36, 40, 48), RGB555(36, 40, 48),
            RGB555(36, 40, 48), RGB555(36, 40, 48), RGB555(36, 40, 48),
            RGB555(36, 40, 48), RGB555(36, 40, 48), RGB555(36, 40, 48),
        };
        FN_GXS_LoadOBJPltt(kTopSilPal, 0u, sizeof(kTopSilPal));
    }

    CellActorSetup setup;
    dn_zero(&setup, sizeof(setup));
    setup.x = 50;
    setup.y = 72;
    setup.priority = 1;
    setup.bgPriority = 1;
    w->sprite_actor = FN_CellActor_Create(w->obj_unit, w->sprite_chars, w->sprite_pal, w->sprite_cell,
                                          &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
    if (w->sprite_actor != NULL) {
        if (FN_PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_NO_FLIP) == 0u) {
            FN_CellActor_SetFlip(w->sprite_actor, 1u, TRUE);
        }
    }

    if ((e->caught || e->seen) && e->species >= 1u && e->species <= 649u &&
        w->footprint_arc != NULL && w->fp_pal != 0u) {
        u32 form_file = dexnav_get_footprint_form_file(e->species, e->form);
        if (form_file == FOOTPRINT_FORM_NONE) {
            w->fp_chars = FN_CellActorSystem_LoadChars(w->footprint_arc, e->species + 5u, TRUE,
                                                       CELL_ACTOR_VRAM_SUB, w->heap_id);
        } else if (w->footprint_form_arc != NULL) {
            w->fp_chars = FN_CellActorSystem_LoadChars(w->footprint_form_arc, form_file, TRUE,
                                                       CELL_ACTOR_VRAM_SUB, w->heap_id);
        }
        if (w->fp_chars != 0u) {
            u32 cell_anim = (e->species <= SPECIES_ARCEUS && form_file != FOOTPRINT_FORM_NONE)
                            ? w->fp_cell_old : w->fp_cell_new;
            dn_zero(&setup, sizeof(setup));
            setup.x = 120;
            setup.y = 88;
            setup.priority = 1;
            setup.bgPriority = 1;
            w->fp_actor = FN_CellActor_Create(w->obj_unit, w->fp_chars, w->fp_pal, cell_anim,
                                              &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        }
    }
}

static void dexnav_app_set_type_icons(DexNavAppWork *w, u8 t1, u8 t2, bool visible) {
    u8 types[2] = { t1, (t2 == t1) ? (u8)TYPE_NULL : t2 };
    void *ui_arc = NULL;

    for (int s = 0; s < 2; s++) {
        if (!visible || types[s] >= TYPE_NULL) {
            if (w->type_actors[s] != NULL) FN_CellActor_SetVisible(w->type_actors[s], FALSE);
            continue;
        }
        if (w->loaded_types[s] != types[s] || w->type_actors[s] == NULL) {
            if (w->type_actors[s] != NULL) { FN_CellActor_Delete(w->type_actors[s]); w->type_actors[s] = NULL; }
            if (w->type_chars[s] != 0u)    { FN_CellActorSystem_FreeChars(w->type_chars[s]); w->type_chars[s] = 0u; }
            if (ui_arc == NULL) ui_arc = FN_ArcSystemCreateFileHandle(FN_getUINarcIdx(), w->heap_id);
            if (ui_arc != NULL) {
                w->type_chars[s] = FN_CellActorSystem_LoadChars(
                    ui_arc, FN_AppMenuCommon_GetTypeIconCharFile(types[s]), FALSE,
                    CELL_ACTOR_VRAM_SUB, w->heap_id);
                CellActorSetup setup;
                dn_zero(&setup, sizeof(setup));
                setup.x = (s16)(168 + s * 40);
                setup.y = 80;
                setup.priority = 1;
                setup.bgPriority = 0;
                w->type_actors[s] = FN_CellActor_Create(w->obj_unit, w->type_chars[s], w->type_pal, w->type_cell,
                                                        &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
                if (w->type_actors[s] != NULL) {
                    static const u8 kTypePal[18] = {
                        0, 0, 1, 1, 0, 0, 2, 1, 0, 0, 1, 2, 0, 1, 1, 2, 0, 2
                    };
                    u8 pal_idx = (types[s] < 18u) ? kTypePal[types[s]] : 0u;
                    FN_CellActor_SetPalette(w->type_actors[s], pal_idx, CELL_ACTOR_PALETTE_ADD);
                }
                w->loaded_types[s] = types[s];
            }
        }
        if (w->type_actors[s] != NULL) FN_CellActor_SetVisible(w->type_actors[s], TRUE);
    }
    if (ui_arc != NULL) FN_ArcToolFree(ui_arc);
}

static void dexnav_app_redraw_bottom_banner(DexNavAppWork *w) {
    void *bmp = FN_BmpWindow_GetBitmap(w->bot_banner_win);
    FN_BitmapFill(bmp, 0u);

    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);

    u32 tab_caught = 0u;
    for (u32 i = 0u; i < w->tab_count; i++) {
        if (w->entries[w->tab_entries[i]].caught) tab_caught++;
    }

    if (e == NULL) {
        dn_draw_ascii(bmp, w->font, w->str_buf, 10, 10, "No wild Pokemon in this area.", DEX_COL_DARK);
    } else {
        if (e->caught || e->seen) {
            dn_draw_msg_id(bmp, w->font, w->str_buf, 10, 4, TEXT_BANK_SPECIES_NAMES,
                           e->species, DEX_COL_DARK, w->heap_id);
        } else {
            dn_draw_ascii(bmp, w->font, w->str_buf, 10, 4, "???", DEX_COL_DARK);
        }

        const char *hab_lbl = (w->active_tab == 0u) ? "Grass / Cave" : "Water / Surf";
        dn_draw_ascii(bmp, w->font, w->str_buf, 10, 20, hab_lbl, DEX_COL_DARK);

        char cnt_buf[32];
        char *p = dn_append_str(cnt_buf, cnt_buf + sizeof(cnt_buf) - 1, "Caught ");
        p = dn_append_u32(p, cnt_buf + sizeof(cnt_buf) - 1, tab_caught);
        p = dn_append_str(p, cnt_buf + sizeof(cnt_buf) - 1, "/");
        dn_append_u32(p, cnt_buf + sizeof(cnt_buf) - 1, w->tab_count);
        s16 cw = dn_measure_ascii(w->font, w->str_buf, cnt_buf);
        s16 right_x = (tab_caught == w->tab_count && w->tab_count > 0u) ? 202 : 230;
        dn_draw_ascii(bmp, w->font, w->str_buf, (s16)(right_x - cw), 20, cnt_buf, DEX_COL_DARK);
    }

    if (w->stamp_actor != NULL) {
        bool complete = (w->tab_count > 0u && tab_caught == w->tab_count);
        FN_CellActor_SetVisible(w->stamp_actor, complete ? TRUE : FALSE);
    }

    dn_BmpWindow_Transfer(w->bot_banner_win);
}

static void dexnav_app_redraw_top(DexNavAppWork *w) {
    void *bmp = FN_BmpWindow_GetBitmap(w->top_text_win);
    FN_BitmapFill(bmp, 0u);

    /* Top Dark Charcoal Header Bar (y=0..23) */
    {
        s16 prefix_w = dn_measure_ascii(w->font, w->str_buf, "DEXNAV - ");
        dn_draw_ascii(bmp, w->font, w->str_buf, 26, 4, "DEXNAV - ", DEX_COL_WHITE);
        dn_draw_msg_id(bmp, w->font, w->str_buf, (s16)(26 + prefix_w), 4, TEXT_BANK_PLACE_NAMES,
                       FN_ZoneData_GetPlaceNameID(w->zone_id), DEX_COL_WHITE, w->heap_id);
    }

    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);
    s32 entry_idx = (e != NULL) ? (s32)w->tab_entries[w->cursor] : -1;

    if (entry_idx != w->top_loaded_entry) {
        w->top_loaded_entry = entry_idx;
        dexnav_app_load_top_sprite_and_fp(w, e);
    }

    if (w->top_ball_actor != NULL) {
        FN_CellActor_SetVisible(w->top_ball_actor, (e != NULL && e->caught) ? TRUE : FALSE);
    }

    char buf[64];
    char *p;
    char *end = buf + sizeof(buf) - 1;

    if (e == NULL) {
        dexnav_app_set_type_icons(w, TYPE_NULL, TYPE_NULL, false);
        if (w->shiny_star_actor != NULL) FN_CellActor_SetVisible(w->shiny_star_actor, FALSE);
        dn_draw_ascii(bmp, w->font, w->str_buf, 144, 48, "No Wild Pokemon", DEX_COL_DARK);
        dn_draw_ascii(bmp, w->font, w->str_buf, 144, 68, "Move to a route", DEX_COL_DARK);
        dn_draw_ascii(bmp, w->font, w->str_buf, 144, 84, "or cave to scan.", DEX_COL_DARK);
        dn_draw_ascii(bmp, w->font, w->str_buf, 18, 152, "No wild Pokemon inhabit this area.", DEX_COL_WHITE);
        dn_BmpWindow_Transfer(w->top_text_win);
        return;
    }

    /* Right White Pokédex Detail Card */
    if (e->caught || e->seen) {
        u16 disp_num = bb2_dex_get_display_number(e->species);
        if (disp_num == 0u) disp_num = e->species;
        p = dn_append_str(buf, end, "#");
        dn_append_u32_pad3(p, end, disp_num);
        dn_draw_ascii(bmp, w->font, w->str_buf, 144, 35, buf, DEX_COL_DARK);
        dn_draw_msg_id(bmp, w->font, w->str_buf, (disp_num >= 1000u) ? 184 : 178, 35,
                       TEXT_BANK_SPECIES_NAMES, e->species, DEX_COL_DARK, w->heap_id);
    } else {
        dn_draw_ascii(bmp, w->font, w->str_buf, 144, 35, "#???  ???", DEX_COL_DARK);
    }

    p = dn_append_str(buf, end, (e->mode == 1u) ? "Land   Lv." : "Water  Lv.");
    p = dn_append_u32(p, end, e->min_lv);
    if (e->max_lv != e->min_lv) {
        p = dn_append_str(p, end, "-");
        dn_append_u32(p, end, e->max_lv);
    }
    dn_draw_ascii(bmp, w->font, w->str_buf, 144, 51, buf, DEX_COL_DARK);

    if (e->caught || e->seen) {
        u8 t1 = (u8)FN_PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_TYPE_1);
        u8 t2 = (u8)FN_PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_TYPE_2);
        dexnav_app_set_type_icons(w, t1, t2, true);
    } else {
        dexnav_app_set_type_icons(w, TYPE_NULL, TYPE_NULL, false);
        dn_draw_ascii(bmp, w->font, w->str_buf, 152, 73, "Unseen Pokemon", DEX_COL_DARK);
    }

    u16 slv = dn_get_search_level(w->dexnav_buf, e->species);
    u16 chain = (dn_get_chain_species(w->dexnav_buf) == e->species) ? dn_get_chain_count(w->dexnav_buf) : 0u;

    dn_draw_ascii(bmp, w->font, w->str_buf, 144, 99, "Search Lv.", DEX_COL_DARK);
    dn_append_u32(buf, end, slv);
    s16 vw = dn_measure_ascii(w->font, w->str_buf, buf);
    dn_draw_ascii(bmp, w->font, w->str_buf, (s16)(240 - vw), 99, buf, DEX_COL_DARK);

    dn_draw_ascii(bmp, w->font, w->str_buf, 144, 115, "Chain", DEX_COL_DARK);
    dn_append_u32(buf, end, chain);
    vw = dn_measure_ascii(w->font, w->str_buf, buf);
    dn_draw_ascii(bmp, w->font, w->str_buf, (s16)(240 - vw), 115, buf, DEX_COL_DARK);

    /* Top-Right Header Shiny Odds (★ 1/4200, hard-locked ON in Boundless Black 2 Enhanced) */
    if (w->game_data != NULL) {
        bool has_charm = false;
        void *bag = FN_GameData_GetBag(w->game_data);
        if (bag != NULL) {
            has_charm = (FN_BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1u, w->heap_id) != FALSE);
        }
        u32 next_slv = (slv < 999u) ? (u32)slv + 1u : 999u;
        u32 next_ch  = (chain < 999u) ? (u32)chain + 1u : 999u;
        u32 denom = dn_calc_shiny_denom((u16)next_slv, next_ch, has_charm ? 3u : 1u, has_charm);
        p = dn_append_str(buf, end, "1/");
        dn_append_u32(p, end, denom);
        s16 sw = dn_measure_ascii(w->font, w->str_buf, buf);
        s16 sx = (s16)(220 - sw);
        dn_draw_ascii(bmp, w->font, w->str_buf, sx, 4, buf, DEX_COL_WHITE);
        if (w->shiny_star_actor != NULL) {
            CellActorPosition pos;
            pos.x = (s16)(sx - 8);
            pos.y = 9;
            FN_CellActor_SetSurfacePosition(w->shiny_star_actor, &pos, CELL_ACTOR_SURFACE_SUB);
            FN_CellActor_SetVisible(w->shiny_star_actor, TRUE);
        }
    } else if (w->shiny_star_actor != NULL) {
        FN_CellActor_SetVisible(w->shiny_star_actor, FALSE);
    }

    /* Bottom Dark Charcoal Pokédex Entry Box (y=140..188) */
    if (w->alert_timer > 0u) {
        dn_draw_ascii(bmp, w->font, w->str_buf, 18, 150, w->alert_text, DEX_COL_WHITE);
    } else {
        Bb2DexNavState *dn = w->dn_state;
        if (dn != NULL && dn->status == 1u) {
            dn_draw_ascii(bmp, w->font, w->str_buf, 18, 150, "It got away! Your chain was broken.", DEX_COL_WHITE);
        } else if (dn != NULL && dn->status == 2u) {
            dn_draw_ascii(bmp, w->font, w->str_buf, 18, 150, "It couldn't be found nearby. Try moving!", DEX_COL_WHITE);
        } else if (dn != NULL && dn->status == 3u) {
            dn_draw_ascii(bmp, w->font, w->str_buf, 18, 150, "You ran away. Your chain was broken.", DEX_COL_WHITE);
        } else if (e->caught || e->seen) {
            if (!draw_pokedex_entry(bmp, w->font, 18, 141, e->species, e->form, DEX_COL_WHITE, w->heap_id)) {
                dn_draw_ascii(bmp, w->font, w->str_buf, 18, 152, "Detected in this area's habitat.", DEX_COL_WHITE);
            }
        } else {
            dn_draw_ascii(bmp, w->font, w->str_buf, 18, 148,
                          "No data recorded for this Pokemon yet.\nSearch the area to investigate.",
                          DEX_COL_WHITE);
        }
    }

    dn_BmpWindow_Transfer(w->top_text_win);
}

static void dexnav_app_refresh_habitat_cells(DexNavAppWork *w) {
    for (u32 cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
        u8 x = (u8)((dn_umod32(cell, 5u)) * 5u + 4u);
        u8 y = (u8)((dn_udiv32(cell, 5u)) * 4u + 6u);
        u8 pal = 11u;
        if (cell < w->tab_count) {
            pal = ((s32)cell == w->cursor) ? 10u : 9u;
        }
        FN_BGSystemSetScriptPaletteNumber(2, x, y, 5, 4, pal);
    }
    FN_BGSystemQueueScriptLoad(2);
}

static void dexnav_app_update_selected_anim(DexNavAppWork *w) {
    if (w->tab_count == 0u || w->cursor < 0 || (u32)w->cursor >= w->tab_count) return;
    if (w->prev_cursor >= 0 && w->prev_cursor != w->cursor && (u32)w->prev_cursor < w->tab_count) {
        u32 p = (u32)w->prev_cursor;
        u32 tx = dn_umod32(p, 5u) * 5u + 4u;
        u32 ty = dn_udiv32(p, 5u) * 4u + 5u;
        u16 f0 = (u16)(16u + p * 32u);
        dn_place_icon_tiles_4x4(1, tx, ty, f0, get_icon_palette_for_entry(&w->entries[w->tab_entries[p]], 5u, 8u));
    }
    w->prev_cursor = w->cursor;

    u32 cur = (u32)w->cursor;
    u32 tx = dn_umod32(cur, 5u) * 5u + 4u;
    u32 ty = dn_udiv32(cur, 5u) * 4u + 5u;
    u16 f0 = (u16)(16u + cur * 32u);
    u16 tile = (w->anim_frame == 0u) ? f0 : (u16)(f0 + 16u);
    dn_place_icon_tiles_4x4(1, tx, ty, tile, get_icon_palette_for_entry(&w->entries[w->tab_entries[cur]], 5u, 8u));
    FN_BGSystemQueueScriptLoad(1);
}

static void dexnav_app_populate_tab(DexNavAppWork *w, u8 tab, s32 select_entry_idx) {
    w->active_tab = tab;
    w->tab_count = 0u;
    w->cursor = 0;
    w->prev_cursor = -1;
    w->anim_tick = 0u;
    w->anim_frame = 0u;

    u8 wanted_mode = (tab == 0u) ? 1u : 2u;
    for (u32 i = 0u; i < w->entry_count && w->tab_count < DEXNAV_HAB_MAX_SLOTS; i++) {
        if (w->entries[i].mode == wanted_mode) {
            if ((s32)i == select_entry_idx) w->cursor = (s32)w->tab_count;
            w->tab_entries[w->tab_count++] = i;
        }
    }

    void *pd_arc = FN_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
    if (pd_arc != NULL) {
        if (tab == 0u) {
            FN_G2DIOLoadArcNCLR(pd_arc, 49u, PALTYPE_MAIN_BG, 0x120u, 0x120u, 0x60u, w->heap_id);
        } else {
            FN_G2DIOLoadArcNCLR(pd_arc, 50u, PALTYPE_MAIN_BG, 0x000u, 0x120u, 0x60u, w->heap_id);
        }
        if (w->cell_blink != NULL) {
            FN_BlinkPaletteAnim_Free(w->cell_blink);
            w->cell_blink = NULL;
        }
        w->cell_blink = FN_BlinkPaletteAnim_Create(0xA0u, 5u, 2u, w->heap_id);
        if (w->cell_blink != NULL) {
            if (tab == 0u) {
                FN_BlinkPaletteAnim_SetPalBufArcTool(w->cell_blink, pd_arc, 49u, 0x90u, 0xA0u);
            } else {
                FN_BlinkPaletteAnim_SetPalBufArcTool(w->cell_blink, pd_arc, 50u, 0x00u, 0x10u);
            }
        }
        FN_ArcToolFree(pd_arc);
    }

    FN_BGSystemFillScriptArea(1, 0, 0, 0, 32, 21, 0);

    for (u32 cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
        if (cell < w->tab_count) {
            const Bb2DexNavZoneEntry *e = &w->entries[w->tab_entries[cell]];
            u32 tx = dn_umod32(cell, 5u) * 5u + 4u;
            u32 ty = dn_udiv32(cell, 5u) * 4u + 5u;
            u16 f0 = (u16)(16u + cell * 32u);
            u16 f1 = (u16)(f0 + 16u);
            dn_load_pokeicon_frames(w->icon_arc, e->species, e->form, 1, f0, f1, w->heap_id);
            dn_place_icon_tiles_4x4(1, tx, ty, f0, get_icon_palette_for_entry(e, 5u, 8u));

            if (w->mark_actors[cell] != NULL) {
                if (e->caught) {
                    FN_CellActor_SetSequence(w->mark_actors[cell], 9u);
                    FN_CellActor_SetVisible(w->mark_actors[cell], TRUE);
                } else if (e->seen) {
                    FN_CellActor_SetSequence(w->mark_actors[cell], 10u);
                    FN_CellActor_SetVisible(w->mark_actors[cell], TRUE);
                } else {
                    FN_CellActor_SetVisible(w->mark_actors[cell], FALSE);
                }
            }
        } else if (w->mark_actors[cell] != NULL) {
            FN_CellActor_SetVisible(w->mark_actors[cell], FALSE);
        }
    }
    FN_BGSystemQueueScriptLoad(1);

    if (w->tab_land_actor != NULL) {
        FN_CellActor_SetVisible(w->tab_land_actor, (w->land_count > 0u) ? TRUE : FALSE);
        FN_CellActor_SetSequence(w->tab_land_actor, (tab == 0u) ? 19u : 16u);
    }
    if (w->tab_water_actor != NULL) {
        FN_CellActor_SetVisible(w->tab_water_actor, (w->water_count > 0u) ? TRUE : FALSE);
        FN_CellActor_SetSequence(w->tab_water_actor, (tab == 1u) ? 20u : 17u);
    }
    if (w->search_btn != NULL) {
        FN_AppTaskMenuWindow_SetActive(w->search_btn, (w->tab_count > 0u) ? TRUE : FALSE);
    }

    dexnav_app_refresh_habitat_cells(w);
    dexnav_app_redraw_bottom_banner(w);
    dexnav_app_redraw_top(w);
    dexnav_app_update_selected_anim(w);
}

static bool dexnav_app_begin_search(DexNavAppWork *w) {
    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);
    if (e == NULL || w->dn_state == NULL) {
        FN_SoundSEPlay(DEXNAV_SE_FAIL);
        return false;
    }

    Bb2DexNavState *dn = w->dn_state;
    if (dn_get_chain_species(w->dexnav_buf) != e->species) {
        dn_reset_chain(w->dexnav_buf);
    }
    dn->species       = e->species;
    dn->form          = e->form;
    dn->min_lv        = e->min_lv;
    dn->max_lv        = e->max_lv;
    dn->zone_id       = w->zone_id;
    dn->active_mode   = e->mode;
    dn->last_mode     = e->mode;
    dn->pending_spawn = 1u;
    dn->rolled        = 0u;
    dn->status        = 0u;
    dn->egg_move_file = lookup_egg_move_file(e->species, e->form);

    FN_SoundSEPlay(DEXNAV_SE_SELECT);
    if (w->search_btn != NULL) {
        FN_AppTaskMenuWindow_SetFlashing(w->search_btn, TRUE);
        w->seq = DEXNAV_SEQ_FLASH_SEARCH;
    } else {
        FN_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
        w->seq = DEXNAV_SEQ_FADE_OUT;
    }
    return true;
}

static void dexnav_app_init_obj(DexNavAppWork *w) {
    FN_CellActorSystem_Create(PTR_CellActorSystemSetupSplit, &kDexNavVRAMConfig, w->heap_id);
    w->obj_unit = FN_CellActorUnit_Create(64, 0, w->heap_id);
    FN_CellActorUnit_UseSystemRenderer(w->obj_unit);
    FN_BGSystemSetBGEnabledA(GX_PLANEMASK_OBJ, TRUE);
    FN_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);

    void *pd_arc = FN_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
    if (pd_arc != NULL) {
        w->hab_pal   = FN_CellActorSystem_LoadPlttRange(pd_arc, 53u, CELL_ACTOR_VRAM_MAIN, 0u, 0u, 8u, w->heap_id);
        w->hab_chars = FN_CellActorSystem_LoadChars(pd_arc, 57u, FALSE, CELL_ACTOR_VRAM_MAIN, w->heap_id);
        w->hab_cell  = FN_CellActorSystem_LoadCellAnims(pd_arc, 63u, 73u, w->heap_id);

        w->top_hab_pal   = FN_CellActorSystem_LoadPlttRange(pd_arc, 53u, CELL_ACTOR_VRAM_SUB, 0x100u, 0u, 8u, w->heap_id);
        w->top_hab_chars = FN_CellActorSystem_LoadChars(pd_arc, 57u, FALSE, CELL_ACTOR_VRAM_SUB, w->heap_id);
        w->top_hab_cell  = FN_CellActorSystem_LoadCellAnims(pd_arc, 63u, 73u, w->heap_id);
        FN_ArcToolFree(pd_arc);

        CellActorSetup setup;
        for (u32 cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
            dn_zero(&setup, sizeof(setup));
            setup.x = (s16)(dn_umod32(cell, 5u) * 40u + 58u);
            setup.y = (s16)(dn_udiv32(cell, 5u) * 32u + 54u);
            setup.sequence = 9;
            setup.priority = 0;
            setup.bgPriority = 1;
            w->mark_actors[cell] = FN_CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                                       &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
            if (w->mark_actors[cell] != NULL) FN_CellActor_SetVisible(w->mark_actors[cell], FALSE);
        }

        dn_zero(&setup, sizeof(setup));
        setup.x = 28;
        setup.y = 183;
        setup.sequence = 19;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->tab_land_actor = FN_CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                                &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);

        dn_zero(&setup, sizeof(setup));
        setup.x = (s16)(w->land_count > 0u ? 68 : 28);
        setup.y = 183;
        setup.sequence = 17;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->tab_water_actor = FN_CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                                 &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);

        dn_zero(&setup, sizeof(setup));
        setup.x = 226;
        setup.y = 20;
        setup.sequence = 27;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->stamp_actor = FN_CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                             &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
        if (w->stamp_actor != NULL) FN_CellActor_SetVisible(w->stamp_actor, FALSE);

        dn_zero(&setup, sizeof(setup));
        setup.x = 136;
        setup.y = 40;
        setup.sequence = 9;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->top_ball_actor = FN_CellActor_Create(w->obj_unit, w->top_hab_chars, w->top_hab_pal, w->top_hab_cell,
                                                &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        if (w->top_ball_actor != NULL) FN_CellActor_SetVisible(w->top_ball_actor, FALSE);
    }

    void *ui_arc = FN_ArcSystemCreateFileHandle(FN_getUINarcIdx(), w->heap_id);
    if (ui_arc != NULL) {
        w->bar_pal   = FN_CellActorSystem_LoadPlttRange(ui_arc, FN_AppMenuCommon_GetTouchBarPaletteFile(),
                                                        CELL_ACTOR_VRAM_MAIN, 0x100u, 0u, 3u, w->heap_id);
        w->bar_chars = FN_CellActorSystem_LoadChars(ui_arc, FN_AppMenuCommon_GetTouchBarCharFile(), FALSE,
                                                    CELL_ACTOR_VRAM_MAIN, w->heap_id);
        w->bar_cell  = FN_CellActorSystem_LoadCellAnims(ui_arc, FN_AppMenuCommon_GetTouchBarCellFile(2u),
                                                        FN_AppMenuCommon_GetTouchBarAnimFile(2u), w->heap_id);

        CellActorSetup setup;
        dn_zero(&setup, sizeof(setup));
        setup.x = 232;
        setup.y = 168;
        setup.sequence = TOUCHBAR_SEQUENCE_RETURN;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->return_btn = FN_CellActor_Create(w->obj_unit, w->bar_chars, w->bar_pal, w->bar_cell,
                                            &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
        if (w->return_btn != NULL) {
            FN_CellActor_SetAutoAnim(w->return_btn, TRUE);
            FN_CellActor_SetAutoAnimSpeed(w->return_btn, 1 << 13);
        }

        w->type_pal  = FN_CellActorSystem_LoadPlttRange(ui_arc, FN_AppMenuCommon_GetTypeIconPaletteFile(),
                                                        CELL_ACTOR_VRAM_SUB, 0x40u, 0u, 3u, w->heap_id);
        w->type_cell = FN_CellActorSystem_LoadCellAnims(ui_arc, FN_AppMenuCommon_GetTypeIconCellFile(2u),
                                                        FN_AppMenuCommon_GetTypeIconAnimFile(2u), w->heap_id);
        w->loaded_types[0] = 0xFFu;
        w->loaded_types[1] = 0xFFu;

        /* Load only 1 palette (slot 6 @ 0xC0) so top_hab_pal @ 0x100 is not overwritten! */
        w->mark_sub_pal   = FN_CellActorSystem_LoadPlttRange(ui_arc, FN_AppMenuCommon_GetMarkingIconPaletteFile(),
                                                             CELL_ACTOR_VRAM_SUB, 0xC0u, 0u, 1u, w->heap_id);
        w->mark_sub_chars = FN_CellActorSystem_LoadChars(ui_arc, FN_AppMenuCommon_GetMarkingIconCharFile(2u), FALSE,
                                                         CELL_ACTOR_VRAM_SUB, w->heap_id);
        w->mark_sub_cell  = FN_CellActorSystem_LoadCellAnims(ui_arc, FN_AppMenuCommon_GetMarkingIconCellFile(2u),
                                                             FN_AppMenuCommon_GetMarkingIconAnimFile(2u), w->heap_id);

        dn_zero(&setup, sizeof(setup));
        setup.x = 200;
        setup.y = 172;
        setup.sequence = 12;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->shiny_star_actor = FN_CellActor_Create(w->obj_unit, w->mark_sub_chars, w->mark_sub_pal, w->mark_sub_cell,
                                                  &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        if (w->shiny_star_actor != NULL) FN_CellActor_SetVisible(w->shiny_star_actor, FALSE);
        FN_ArcToolFree(ui_arc);
    }

    if (w->footprint_arc != NULL) {
        w->fp_pal      = FN_CellActorSystem_LoadPlttRange(w->footprint_arc, 0u, CELL_ACTOR_VRAM_SUB,
                                                          0xA0u, 0u, 1u, w->heap_id);
        w->fp_cell_old = FN_CellActorSystem_LoadCellAnims(w->footprint_arc, 2u, 1u, w->heap_id);
        w->fp_cell_new = FN_CellActorSystem_LoadCellAnims(w->footprint_arc, 4u, 3u, w->heap_id);
    }
}

/* ============================================================================
 * DXNV Entry Points (called by BB2 v1.1.0 AL[4] @ 0x022149c4 / 49f8 / 480c)
 * ============================================================================ */

u32 dxnv_init(void *gsys, Bb2DexNavState *dn_state, u8 *dexnav_buf) {
    FN_HeapCreateChild(HEAPID_USER, DEXNAV_APP_HEAP, DEXNAV_APP_HEAP_SIZE);
    DexNavAppWork *w = (DexNavAppWork *)FN_HeapAllocate(DEXNAV_APP_HEAP, sizeof(DexNavAppWork), TRUE, "dxnv", 1);
    dn_zero(w, sizeof(*w));
    s_app = w;

    w->gsys       = gsys;
    w->game_data  = FN_GSYS_GetGameData(gsys);
    w->dn_state   = dn_state;
    w->dexnav_buf = dexnav_buf;
    w->heap_id    = DEXNAV_APP_HEAP;
    w->zone_id    = FN_PlayerState_GetZoneID(FN_GameData_GetPlayerState(w->game_data));
    w->prev_cursor      = -1;
    w->top_loaded_entry = -1;

    FN_BGSystemSetEnabledBGsA(0u);
    FN_BGSystemSetEnabledBGsB(0u);
    dn_G2_BlendNone();
    dn_G2S_BlendNone();
    dn_GX_SetMasterBrightness(-16);
    dn_GXS_SetMasterBrightness(-16);
    FN_BGSystemSetDisplayLayout(GX_DISP_SELECT_SUB_MAIN);
    dn_GX_SetDispSelect(GX_DISP_SELECT_SUB_MAIN);

    FN_BGSystemSetVRAMBanks(&kDexNavVRAMConfig);
    FN_BGSystemCreate(w->heap_id);
    {
        BGSystemLCDConfig cfg = { GX_DISPMODE_GRAPHICS, GX_BGMODE_0, GX_BGMODE_0, GX_BG0_AS_2D };
        FN_BGSystemSetLCDConfig(&cfg);
    }

    /* Main Screen BGs (Bottom Touch Screen) */
    {
        BGSetup s0 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x4000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(0, &s0, BGMODE_TEXT);
        FN_BGSystemClearScript(0);
        FN_BGSystemClearCharCore(0, 0x20, 0, w->heap_id);
        FN_BGSystemSetBGEnabled(0, TRUE);
    }
    {
        BGSetup s1 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0800), GX_BG_CHARBASE(0x08000), 0x8000,
                       GX_BG_EXTPLTT_01, 1, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(1, &s1, BGMODE_TEXT);
        FN_BGSystemClearScript(1);
        FN_BGSystemClearCharCore(1, 0x20, 0, w->heap_id);
        FN_BGSystemSetBGEnabled(1, TRUE);
    }
    {
        BGSetup s2 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1000), GX_BG_CHARBASE(0x10000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(2, &s2, BGMODE_TEXT);
        FN_BGSystemClearScript(2);
        FN_BGSystemSetBGEnabled(2, TRUE);
    }
    {
        BGSetup s3 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1800), GX_BG_CHARBASE(0x18000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(3, &s3, BGMODE_TEXT);
        FN_BGSystemClearScript(3);
        FN_BGSystemSetBGEnabled(3, TRUE);
    }

    /* Sub Screen BGs (Top Screen) */
    {
        BGSetup s4 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x8000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(4, &s4, BGMODE_TEXT);
        FN_BGSystemClearScript(4);
        FN_BGSystemClearCharCore(4, 0x20, 0, w->heap_id);
        FN_BGSystemSetBGEnabled(4, TRUE);
    }
    {
        BGSetup s6 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1000), GX_BG_CHARBASE(0x10000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(6, &s6, BGMODE_TEXT);
        FN_BGSystemClearScript(6);
        FN_BGSystemSetBGEnabled(6, TRUE);
    }
    {
        BGSetup s7 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1800), GX_BG_CHARBASE(0x18000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(7, &s7, BGMODE_TEXT);
        FN_BGSystemClearScript(7);
        FN_BGSystemSetBGEnabled(7, TRUE);
    }

    /* Load Official Pokédex Habitat List (Main BG2/BG3) & Pokédex Detail (Sub BG6/BG7) */
    {
        void *pd = FN_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
        if (pd != NULL) {
            FN_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x000u, 0x000u, 0x040u, w->heap_id);
            FN_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x080u, 0x080u, 0x020u, w->heap_id);
            FN_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x120u, 0x120u, 0x060u, w->heap_id);
            FN_BGSystemLoadArcNCGRStatic(pd, 58u, 2, 0u, 0u, FALSE, w->heap_id);
            FN_LoadBGScreenNoReserve(pd, 128u, 2, 0u, 0u, FALSE, w->heap_id);
            FN_BGSystemLoadArcNCGRStatic(pd, 58u, 3, 0u, 0u, FALSE, w->heap_id);
            FN_LoadBGScreenNoReserve(pd, 115u, 3, 0u, 0u, FALSE, w->heap_id);

            FN_G2DIOLoadArcNCLR(pd, 9u, PALTYPE_SUB_BG, 0x000u, 0x000u, 0x040u, w->heap_id);
            FN_BGSystemLoadArcNCGRStatic(pd, 0x1Au, 6, 0u, 0u, FALSE, w->heap_id);
            FN_LoadBGScreenNoReserve(pd, 0x29u, 6, 0u, 0u, FALSE, w->heap_id);
            FN_BGSystemLoadArcNCGRStatic(pd, 0x1Au, 7, 0u, 0u, FALSE, w->heap_id);
            FN_LoadBGScreenNoReserve(pd, 0x20u, 7, 0u, 0u, FALSE, w->heap_id);
            FN_ArcToolFree(pd);
        }
    }

    FN_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_MAIN_BG, 15u * 32u, 32u, w->heap_id);
    FN_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_SUB_BG,  15u * 32u, 32u, w->heap_id);

    dn_load_native_touch_bar_bg(1, 1u, 12u, 14u, w->heap_id);

    w->icon_arc           = FN_ArcSystemCreateFileHandle(ARCID_POKEICON, w->heap_id);
    w->pkmgra_arc         = FN_MakePokemonGraphicArcHandle(w->heap_id);
    w->footprint_arc      = FN_ArcSystemCreateFileHandle(ARCID_POKEMON_FOOTPRINT, w->heap_id);
    w->footprint_form_arc = FN_ArcSystemCreateFileHandle(ARCID_POKEMON_FOOTPRINT_FORM, w->heap_id);
    dn_upload_pokeicon_palettes(1, w->icon_arc, 5u, 8u, RGB555(44, 52, 56), w->heap_id);

    FN_BmpWindow_InitAllocator(w->heap_id);
    w->font        = FN_FontCreate(ARCID_FONT, 0u, 0u, FALSE, w->heap_id);
    w->str_buf     = FN_StringBufCreate(128u, w->heap_id);
    w->print_queue = FN_PrintQueue_CreateDefault(w->heap_id);

    w->entry_count = collect_zone_species(w->game_data, w->entries, BB2_DEXNAV_MAX_ZONE_SPECIES);
    w->land_count = 0u;
    w->water_count = 0u;
    for (u32 i = 0u; i < w->entry_count; i++) {
        if (w->entries[i].mode == 1u) w->land_count++;
        else w->water_count++;
    }

    u8  init_tab   = (w->land_count > 0u) ? 0u : ((w->water_count > 0u) ? 1u : 0u);
    s32 init_entry = -1;
    if (dn_state != NULL && dn_state->species != 0u) {
        for (u32 i = 0u; i < w->entry_count; i++) {
            if (w->entries[i].species == dn_state->species && w->entries[i].form == dn_state->form) {
                init_tab   = (w->entries[i].mode == 2u) ? 1u : 0u;
                init_entry = (s32)i;
                break;
            }
        }
    }

    w->bot_banner_win = FN_BmpWindow_CreateDynamic(0, 1, 0, 30, 5, 15, FALSE);
    FN_BmpWindow_FlushMap(w->bot_banner_win);
    FN_BitmapFill(FN_BmpWindow_GetBitmap(w->bot_banner_win), 0u);
    FN_BmpWindow_FlushChar(w->bot_banner_win);

    w->task_res          = FN_AppTaskMenuResource_Create(0, 2, w->font, w->print_queue, w->heap_id);
    w->search_item.str   = FN_StringBufCreate(24u, w->heap_id);
    w->search_item.color = DEX_COL_TASKBTN;
    w->search_item.type  = 0u;
    dn_load_ascii_strbuf(w->search_item.str, "Search");
    w->search_btn = FN_AppTaskMenuWindow_CreateEx(w->task_res, &w->search_item, 14, 21, 13, 3, 1u, TRUE, w->heap_id);

    w->top_text_win = FN_BmpWindow_CreateDynamic(4, 0, 0, 32, 24, 15, FALSE);
    FN_BmpWindow_FlushMap(w->top_text_win);
    FN_BitmapFill(FN_BmpWindow_GetBitmap(w->top_text_win), 0u);
    FN_BmpWindow_FlushChar(w->top_text_win);

    dexnav_app_init_obj(w);
    dexnav_app_populate_tab(w, init_tab, init_entry);

    for (int f = 0; f < 4; f++) {
        FN_PrintQueue_Main(w->print_queue);
        FN_AppTaskMenuWindow_Update(w->search_btn);
    }
    FN_CellActorSystem_Draw();
    FN_BGSystemUpdate();
    w->vblank_tcb = FN_VBlankTCBAdd(dexnav_app_vblank, w, 0u);

    FN_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_IN, WIPE_TYPE_FADE_IN, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
    w->seq = DEXNAV_SEQ_FADE_IN;
    return 1u;
}

u32 dxnv_main(void) {
    DexNavAppWork *w = s_app;
    if (w == NULL) return 1u;

    FN_PrintQueue_Main(w->print_queue);
    if (w->search_btn != NULL) FN_AppTaskMenuWindow_Update(w->search_btn);
    if (w->cell_blink != NULL && w->tab_count > 0u) FN_BlinkPaletteAnim_Main(w->cell_blink);

    w->scroll_tick++;
    if (w->scroll_tick >= 4u) {
        w->scroll_tick = 0u;
        FN_BGSystemMoveBGRequest(3, BG_MOVE_RIGHT, 1);
        FN_BGSystemMoveBGRequest(7, BG_MOVE_RIGHT, 1);
    }

    FN_CellActorSystem_Draw();

    if (w->seq == DEXNAV_SEQ_FADE_IN) {
        if (FN_WipeIsFinished()) w->seq = DEXNAV_SEQ_MAIN;
        return 0u;
    }
    if (w->seq == DEXNAV_SEQ_FLASH_SEARCH) {
        if (w->search_btn == NULL || FN_AppTaskMenuWindow_IsFlashFinished(w->search_btn)) {
            FN_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return 0u;
    }
    if (w->seq == DEXNAV_SEQ_FLASH_BACK) {
        if (w->return_btn == NULL || !FN_CellActor_IsAnimActive(w->return_btn)) {
            FN_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return 0u;
    }
    if (w->seq == DEXNAV_SEQ_FADE_OUT) {
        return FN_WipeIsFinished() ? 1u : 0u;
    }

    if (w->alert_timer > 0u) {
        w->alert_timer--;
        if (w->alert_timer == 0u) dexnav_app_redraw_top(w);
    }

    if (w->tab_count > 0u) {
        w->anim_tick++;
        if (w->anim_tick >= 8u) {
            w->anim_tick = 0u;
            w->anim_frame ^= 1u;
            dexnav_app_update_selected_anim(w);
        }
    }

    u32 trg = FN_HIDGetPressedKeys();
    bool moved = false;

    u32 tx = 0u, ty = 0u;
    if (FN_HIDGetTouchPressedPoint(&tx, &ty)) {
        if (ty >= 168u && tx >= 224u) {
            trg |= PAD_BUTTON_B;
        } else if (ty >= 168u && tx >= 112u && tx < 224u && w->tab_count > 0u) {
            trg |= PAD_BUTTON_A;
        } else if (ty >= 168u && tx >= 8u && tx < 48u && w->land_count > 0u) {
            if (w->active_tab != 0u) {
                FN_SoundSEPlay(DEXNAV_SE_TAB);
                dexnav_app_populate_tab(w, 0u, -1);
                return 0u;
            }
        } else if (ty >= 168u && tx >= 48u && tx < 88u && w->water_count > 0u) {
            if (w->active_tab != 1u) {
                FN_SoundSEPlay(DEXNAV_SE_TAB);
                dexnav_app_populate_tab(w, 1u, -1);
                return 0u;
            }
        } else if (ty >= 40u && ty < 168u) {
            for (u32 cell = 0u; cell < w->tab_count; cell++) {
                u32 x0 = dn_umod32(cell, 5u) * 40u + 28u;
                u32 y0 = dn_udiv32(cell, 5u) * 32u + 44u;
                if (tx >= x0 && tx < x0 + 38u && ty >= y0 && ty < y0 + 30u) {
                    if ((s32)cell == w->cursor) {
                        trg |= PAD_BUTTON_A;
                    } else {
                        w->cursor = (s32)cell;
                        moved = true;
                        FN_SoundSEPlay(DEXNAV_SE_MOVE);
                    }
                    break;
                }
            }
        }
    }

    if ((trg & (PAD_BUTTON_L | PAD_BUTTON_R)) && w->land_count > 0u && w->water_count > 0u) {
        FN_SoundSEPlay(DEXNAV_SE_TAB);
        dexnav_app_populate_tab(w, (u8)(w->active_tab ^ 1u), -1);
        return 0u;
    }

    if (w->tab_count > 1u && !moved) {
        s32 next = w->cursor;
        if (trg & PAD_KEY_RIGHT) {
            next = (s32)dn_umod32((u32)(w->cursor + 1), w->tab_count);
        } else if (trg & PAD_KEY_LEFT) {
            next = (s32)dn_umod32((u32)(w->cursor + (s32)w->tab_count - 1), w->tab_count);
        } else if (trg & PAD_KEY_DOWN) {
            if (w->cursor + 5 < (s32)w->tab_count) next = w->cursor + 5;
        } else if (trg & PAD_KEY_UP) {
            if (w->cursor >= 5) next = w->cursor - 5;
        }
        if (next != w->cursor) {
            w->cursor = next;
            moved = true;
            FN_SoundSEPlay(DEXNAV_SE_MOVE);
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
        if (dexnav_app_begin_search(w)) return 0u;
    } else if (trg & PAD_BUTTON_B) {
        FN_SoundSEPlay(DEXNAV_SE_CANCEL);
        if (w->return_btn != NULL) {
            FN_CellActor_SetSequence(w->return_btn, TOUCHBAR_SEQUENCE_RETURN_PRESSED);
            w->seq = DEXNAV_SEQ_FLASH_BACK;
        } else {
            FN_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return 0u;
    }

    return 0u;
}

u32 dxnv_exit(void) {
    DexNavAppWork *w = s_app;
    if (w == NULL) return 1u;

    if (w->vblank_tcb != NULL) { FN_TCBRemove(w->vblank_tcb); w->vblank_tcb = NULL; }
    if (w->cell_blink != NULL) { FN_BlinkPaletteAnim_Free(w->cell_blink); w->cell_blink = NULL; }

    if (w->search_btn != NULL)      { FN_AppTaskMenuWindow_Free(w->search_btn); w->search_btn = NULL; }
    if (w->search_item.str != NULL) { FN_StringBufFree(w->search_item.str); w->search_item.str = NULL; }
    if (w->task_res != NULL)        { FN_AppTaskMenuResource_Free(w->task_res); w->task_res = NULL; }

    dexnav_app_free_top_sprite(w);
    dexnav_app_free_top_footprint(w);
    if (w->fp_cell_old != 0u) FN_CellActorSystem_FreeCellAnims(w->fp_cell_old);
    if (w->fp_cell_new != 0u) FN_CellActorSystem_FreeCellAnims(w->fp_cell_new);
    if (w->fp_pal != 0u)      FN_CellActorSystem_FreePltt(w->fp_pal);

    for (u32 i = 0u; i < DEXNAV_HAB_MAX_SLOTS; i++) {
        if (w->mark_actors[i] != NULL) FN_CellActor_Delete(w->mark_actors[i]);
    }
    if (w->tab_land_actor != NULL)  FN_CellActor_Delete(w->tab_land_actor);
    if (w->tab_water_actor != NULL) FN_CellActor_Delete(w->tab_water_actor);
    if (w->stamp_actor != NULL)     FN_CellActor_Delete(w->stamp_actor);
    if (w->hab_cell != 0u)          FN_CellActorSystem_FreeCellAnims(w->hab_cell);
    if (w->hab_chars != 0u)         FN_CellActorSystem_FreeChars(w->hab_chars);
    if (w->hab_pal != 0u)           FN_CellActorSystem_FreePltt(w->hab_pal);

    if (w->top_ball_actor != NULL)  FN_CellActor_Delete(w->top_ball_actor);
    if (w->top_hab_cell != 0u)      FN_CellActorSystem_FreeCellAnims(w->top_hab_cell);
    if (w->top_hab_chars != 0u)     FN_CellActorSystem_FreeChars(w->top_hab_chars);
    if (w->top_hab_pal != 0u)       FN_CellActorSystem_FreePltt(w->top_hab_pal);

    if (w->return_btn != NULL)      FN_CellActor_Delete(w->return_btn);
    if (w->bar_cell != 0u)          FN_CellActorSystem_FreeCellAnims(w->bar_cell);
    if (w->bar_chars != 0u)         FN_CellActorSystem_FreeChars(w->bar_chars);
    if (w->bar_pal != 0u)           FN_CellActorSystem_FreePltt(w->bar_pal);

    for (int s = 0; s < 2; s++) {
        if (w->type_actors[s] != NULL) FN_CellActor_Delete(w->type_actors[s]);
        if (w->type_chars[s] != 0u)    FN_CellActorSystem_FreeChars(w->type_chars[s]);
    }
    if (w->type_cell != 0u)         FN_CellActorSystem_FreeCellAnims(w->type_cell);
    if (w->type_pal != 0u)          FN_CellActorSystem_FreePltt(w->type_pal);

    if (w->shiny_star_actor != NULL) FN_CellActor_Delete(w->shiny_star_actor);
    if (w->mark_sub_cell != 0u)     FN_CellActorSystem_FreeCellAnims(w->mark_sub_cell);
    if (w->mark_sub_chars != 0u)    FN_CellActorSystem_FreeChars(w->mark_sub_chars);
    if (w->mark_sub_pal != 0u)      FN_CellActorSystem_FreePltt(w->mark_sub_pal);

    if (w->obj_unit != NULL) { FN_CellActorUnit_Delete(w->obj_unit); w->obj_unit = NULL; }
    FN_CellActorSystem_Delete();

    if (w->print_queue != NULL) {
        FN_PrintQueue_Clear(w->print_queue);
        FN_PrintQueue_Free(w->print_queue);
    }
    if (w->str_buf != NULL) FN_StringBufFree(w->str_buf);
    if (w->font != NULL)    FN_FontFree(w->font);

    if (w->bot_banner_win != NULL) FN_BmpWindow_Free(w->bot_banner_win);
    if (w->top_text_win != NULL)   FN_BmpWindow_Free(w->top_text_win);
    FN_BmpWindow_FreeAllocator();

    if (w->footprint_form_arc != NULL) FN_ArcToolFree(w->footprint_form_arc);
    if (w->footprint_arc != NULL)      FN_ArcToolFree(w->footprint_arc);
    if (w->pkmgra_arc != NULL)         FN_ArcToolFree(w->pkmgra_arc);
    if (w->icon_arc != NULL)           FN_ArcToolFree(w->icon_arc);

    for (u8 bg = 0u; bg <= 7u; bg++) {
        if (bg == 5u) continue;
        FN_BGSystemReleaseBG(bg);
    }
    FN_BGSystemFree();

    dn_GX_SetMasterBrightness(-16);
    dn_GXS_SetMasterBrightness(-16);
    dn_G2_BlendNone();
    dn_G2S_BlendNone();
    FN_BGSystemSetEnabledBGsA(0u);
    FN_BGSystemSetEnabledBGsB(0u);
    FN_BGSystemSetDisplayLayout(GX_DISP_SELECT_MAIN_SUB);
    dn_GX_SetDispSelect(GX_DISP_SELECT_MAIN_SUB);

    FN_HeapFree(w);
    s_app = NULL;
    FN_HeapDelete(DEXNAV_APP_HEAP);
    return 1u;
}

typedef struct {
    u32 magic;
    u32 (*init)(void *, Bb2DexNavState *, u8 *);
    u32 (*main)(void);
    u32 (*exit)(void);
} DxnvHeader;

__attribute__((section(".dexnav_header"), used))
const DxnvHeader kDxnvHeader = {
    0x564E5844u, /* "DXNV" */
    dxnv_init,
    dxnv_main,
    dxnv_exit,
};
