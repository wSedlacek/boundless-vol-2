#include "unwritten_factory.h"
#include <stdlib.h>
#include <string.h>
#include "unwritten_bw1_offsets.h"
#include "unwritten_frontier_ui.h"
#include "battle/facility/facility_tool.h"
#include "constants/arc.h"
#include "constants/text_banks.h"
#include "field/event/event_trial_house_work.h"
#include "field/map/map.h"
#include "field/menu/menu_message_bg.h"
#include "field/player/player_state.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_graphics.h"
#include "gfl/gfl_random.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "nitro/hw.h"
#include "pml/pml_species_names.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_battle_subway.h"
#include "system/ui/ui_print_system.h"
#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"

/* Factory rental screen:
 *   y=0..88   : pure top sky (col 0 on both wings)
 *   y=88..96  : top conveyor trim (col 0 left, col 250 right — avoids 1px dark cap at col 255)
 *   y=96..152 : 16px repeating conveyor belt & roller bolts from x=240..256 (always clear of
 *               icons and cursor, and in exact 16px phase with x=0..16!) -> zero smearing!
 *   y=152..192: bottom cyan info bar (cols 0 & 255) */
static const short kFactoryWideMain[][8] = {
    WIDE_FILL(WIDE_BG(1), 0, 88, -32, 0, 0),
    WIDE_FILL(WIDE_BG(1), 0, 88, 256, 288, 0),
    WIDE_FILL(WIDE_BG(1), 88, 96, -32, 0, 0),
    WIDE_FILL(WIDE_BG(1), 88, 96, 256, 288, 250),
    WIDE_COPY(WIDE_BG(1), 96, 152, 240, 256, -272),
    WIDE_COPY(WIDE_BG(1), 96, 152, 240, 256, -256),
    WIDE_COPY(WIDE_BG(1), 96, 152, 240, 256, 16),
    WIDE_COPY(WIDE_BG(1), 96, 152, 240, 256, 32),
    WIDE_FILL(WIDE_BG(1), 152, 192, -32, 0, 0),
    WIDE_FILL(WIDE_BG(1), 152, 192, 256, 288, 255),
    WIDE_MOVE(WIDE_BG(1), 0, 192, 0, 256, 0),
};
#endif

typedef struct {
    u16 limit, first, last;
    u8 iv, promote;
} FactoryRange;

typedef struct {
    u16 trainers[8][2][2];
    FactoryRange openRentals[10], standard[10], openEnemies[10];
} FactoryTables;

_Static_assert(sizeof(FactoryTables) == 304, "Reforged Factory overlay layout");

typedef struct {
    u32 id, pid;
    u16 file;
    u8 iv, reserved;
} Rental;

_Static_assert(sizeof(Rental) * 3 == sizeof(((UnwrittenFrontierRest *)0)->payload), "Factory rental save layout");

enum { FIRST_SET = 1658, SET_COUNT = 950 };
enum { IDLE, SELECTING, READY, BATTLING, SWAPPING };
static struct {
    FactoryTables data;
    UnwrittenFactoryRecord record;
    BSubwayPokemon pool[6], team[3];
    u16 poolFiles[6], teamFiles[3], enemyFiles[3];
    u16 opponents[7];
    unsigned mode, round, count, focus, phase;
    unsigned menu, selection;
} run;

u16 unwritten_factory_level(GameData *game, PokemonParty *party)
{
    if (run.phase == BATTLING && run.mode >= 2 &&
        PlayerState_GetZoneID(GameData_GetPlayerState(game)) == UNWRITTEN_SINNOH_ZONE_BASE + 562) {
        TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
        if (work && party == work->party) return 100;
    }
    return 50;
}

static bool clashes(const BSubwayPokemon *team, unsigned count, u16 species, u16 item)
{
    for (unsigned i = 0; i < count; i++)
        if (team[i].species == species || (item && team[i].item == item)) return true;
    return false;
}

static bool draw(TrialHouseWork *work, BSubwayPokemon *team, u16 *files, unsigned slot, const FactoryRange *range)
{
    unsigned size = range->last - range->first + 1;
    unsigned start = GFL_RandomLCAlt(size);
    for (unsigned i = 0; i < size; i++) {
        unsigned file = FIRST_SET + range->first - 1 + (start + i) % size;
        BSubwayPokemonData data;
        GFL_ArcSystemRead(&data, 211, file);
        if (clashes(team, slot, data.species, data.item) ||
            clashes(run.team, run.count, data.species, data.item)) continue;
        u32 seed = GFL_RandomLCAlt(65536) | (GFL_RandomLCAlt(65536) << 16);
        BattleInst_MakeRomPokemon(&team[slot], 211, file, seed, 0, range->iv, 0, FALSE, work->heapId);
        // Zero requests a new personality from MakeRomPokemon on reload.
        if (!team[slot].personality) continue;
        files[slot] = file;
        return true;
    }
    return false;
}

static bool load_tables(unsigned mode)
{
    run.phase = IDLE;
    if (mode >= 4 || GFL_ArcSystemGetDataLength(211, 2609) != sizeof(run.data)) return false;
    GFL_ArcSystemRead(&run.data, 211, 2609);
    run.mode = mode;
    run.count = run.round = run.focus = 0;
    run.record = unwritten_factory_record(mode);
    return true;
}

bool unwritten_factory_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest)
{
    if (!work || !rest || run.phase != READY || run.count != 3 || !run.round || run.round >= 7) return false;
    Rental team[3];
    for (unsigned i = 0; i < 3; i++) {
        const BSubwayPokemon *mon = &run.team[i];
        team[i] = (Rental){mon->id, mon->personality, run.teamFiles[i], mon->ivs.stat.hp, 0};
    }
    rest->mode = run.mode;
    rest->round = run.round;
    memcpy(rest->trainers, run.opponents, sizeof(run.opponents));
    memcpy(rest->payload, team, sizeof(team));
    // A swap happens after result() recorded the last win.
    unwritten_factory_store(run.mode, run.record);
    return true;
}

bool unwritten_factory_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest)
{
    if (!work || !rest || !rest->round || rest->round >= 7 || !load_tables(rest->mode)) return false;
    unsigned tier = run.record.rooms < 7 ? run.record.rooms : 7;
    for (unsigned i = 0; i < 7; i++) {
        unsigned id = rest->trainers[i];
        const u16 *range = run.data.trainers[tier][i == 6];
        if (i == 6 && !(run.mode & 1) && (tier == 2 || tier == 6)) {
            if (id != (tier == 2 ? 309 : 310)) return false;
        } else if (id < range[0] || id >= range[1]) return false;
        for (unsigned j = 0; j < i; j++) if (id == rest->trainers[j]) return false;
    }
    Rental team[3];
    memcpy(team, rest->payload, sizeof(team));
    for (unsigned i = 0; i < 3; i++) {
        const Rental *r = &team[i];
        if (r->file < FIRST_SET || r->file >= FIRST_SET + SET_COUNT || r->iv > 31 || !r->pid ||
            GFL_ArcSystemGetDataLength(211, r->file) != sizeof(BSubwayPokemonData)) return false;
        BattleInst_MakeRomPokemon(&run.team[i], 211, r->file, r->id, r->pid, r->iv, 0, FALSE, work->heapId);
        if (clashes(run.team, i, run.team[i].species, run.team[i].item)) return false;
        run.teamFiles[i] = r->file;
    }
    memcpy(run.opponents, rest->trainers, sizeof(run.opponents));
    run.round = rest->round;
    run.count = 3;
    run.phase = READY;
    return true;
}

static bool start(TrialHouseWork *work, unsigned mode)
{
    if (!load_tables(mode)) return false;
    unsigned tier = run.record.rooms < 7 ? run.record.rooms : 7;
    for (unsigned i = 0; i < 7; i++) {
        const u16 *range = run.data.trainers[tier][i == 6];
        unsigned id = range[0] + GFL_RandomLCAlt(range[1] - range[0]);
        for (unsigned j = 0; j < i; ) {
            if (id != run.opponents[j++]) continue;
            id = id + 1 == range[1] ? range[0] : id + 1;
            j = 0;
        }
        run.opponents[i] = id;
    }
    if (!(mode & 1) && (tier == 2 || tier == 6)) run.opponents[6] = tier == 2 ? 309 : 310;
    const FactoryRange *ranges = mode >= 2 ? run.data.openRentals : run.data.standard;
    unsigned improved = run.record.trades / 7;
    if (improved > 5) improved = 5;
    for (unsigned i = 0; i < 6; i++) {
        unsigned index = tier + (i >= 6 - improved && ranges[tier].promote);
        if (!draw(work, run.pool, run.poolFiles, i, &ranges[index])) return false;
    }
    TrialHouse_SetBattleMode(work, mode & 1);
    work->capacity = 3;
    run.phase = SELECTING;
    return true;
}

static u16 battle(TrialHouseWork *work)
{
    if (run.round >= 7 || run.count != 3) return 0;
    unsigned id = run.opponents[run.round];
    void *pool = BattleInst_MakeRomTrainer(&work->trainer, 212, 329 + id, 15, work->heapId);
    GFL_HeapFree(pool);
    const FactoryRange *range = run.mode >= 2 ? run.data.openEnemies : run.data.standard;
    while (id >= range->limit) range++;
    for (unsigned i = 0; i < 3; i++)
        if (!draw(work, work->trainer.pokemon, run.enemyFiles, i, range)) return 0;
    BattleInst_MakeParty(work->party, run.team, run.mode >= 2 ? 100 : 50, 3, work->heapId);
    work->stats[7] = 0;
    run.phase = BATTLING;
    return run.round + 1;
}

static u16 result(GameData *game, bool won)
{
    static const u8 awards[] = {5, 5, 5, 5, 7, 7, 8, 9};
    run.phase = IDLE;
    if (!won) {
        run.record.rooms = run.record.trades = 0;
        unwritten_factory_store(run.mode, run.record);
        return 0;
    }
    unsigned wins = run.record.rooms * 7 + ++run.round;
    if (wins > run.record.best) run.record.best = wins > 9999 ? 9999 : wins;
    if (run.round < 7) {
        unwritten_factory_store(run.mode, run.record);
        run.phase = SWAPPING;
        return 1;
    }
    bool boss = run.opponents[6] >= 309;
    unsigned bp = boss ? 20 : awards[run.record.rooms < 7 ? run.record.rooms : 7];
    if (run.record.rooms < 9999 / 7) run.record.rooms++;
    unwritten_factory_store(run.mode, run.record);
    BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), bp);
    return boss ? wins : bp;
}

enum { RENT = 0x246, TAKE, RETURN_RENTAL, READ_CHOICE };
enum { CANCEL_CHOICE = 6, NO_CHOICE = 7, ART_FILE = 3093 };

typedef struct {
    u16 colors[5][16];
    u8 screen[768 * 32];
    u8 cursor[25 * 32];
} FactoryArt;

_Static_assert(sizeof(FactoryArt) == 25536, "Factory rental graphics layout");

typedef struct {
    FactoryArt *art;
    BmpWindow *window;
    StringBuf *text;
    Font *font;
    MessageData *items, *moves;
    BSubwayPokemon *choices;
    int planes;
    u16 previous[11][16];
    unsigned cursor, count, first;
} FactoryMenu;

static void print_line(FactoryMenu *menu, unsigned x, unsigned y, unsigned width)
{
    GFLBitmap *dest = BmpWindow_GetBitmap(menu->window);
    unsigned length = GFL_FontGetBlockWidth(menu->text, menu->font, 0);
    if (length <= width) {
        GFL_TextRendererDrawToBitmapEx(dest, x + (width - length) / 2, y, menu->text,
                                      menu->font, PRINT_COLOR(14, 15, 0));
        return;
    }
    // Longer Gen 5 move names must fit the original 80-pixel panel.
    u8 pixels[192 * 16 / 2] = {0};
    GFLBitmap line = {pixels, 192, 16, 32, GFL_BITMAP_WRAPPED};
    GFL_TextRendererDrawToBitmapEx(&line, 0, 0, menu->text, menu->font, PRINT_COLOR(14, 15, 0));
    if (length > line.width) length = line.width;
    for (unsigned i = 0; i < width; i++)
        GFL_BitmapCopyArea(&line, dest, i * length / width, 0, x + i, y, 1, 16, 0);
}

static void caption(FactoryMenu *menu, unsigned x, unsigned y, unsigned width, const char *text)
{
    u16 chars[48];
    unsigned i = 0;
    for (; text[i] && i < 47; i++) chars[i] = (u8)text[i];
    chars[i] = 0xffff;
    GFL_StringBufLoadString(menu->text, chars);
    print_line(menu, x, y, width);
}

static void refresh_menu(FactoryMenu *menu)
{
    GFLBitmap *bmp = BmpWindow_GetBitmap(menu->window);
    memcpy(bmp->pixels, menu->art->screen, sizeof(menu->art->screen));
    GFLBitmap frame = {menu->art->cursor, 40, 40, 32, GFL_BITMAP_WRAPPED};
    GFL_BitmapCopyArea(&frame, bmp, 0, 0, (menu->first + menu->cursor * 5) * 8 - 4, 100, 40, 40, 0);
    const BSubwayPokemon *mon = menu->choices + menu->cursor;
    GFL_MessageDataLoadStringBuffer(g_PMLSpeciesNamesResident, mon->species, menu->text);
    print_line(menu, 4, 43, 74);
    caption(menu, 4, 62, 74, run.mode >= 2 ? "Lv. 100" : "Lv. 50");
    for (unsigned i = 0; i < 4; i++) {
        if (!mon->moves[i]) continue;
        GFL_MessageDataLoadStringBuffer(menu->moves, mon->moves[i], menu->text);
        print_line(menu, 81, 10 + i * 17, 78);
    }
    caption(menu, 171, 9, 82, "Your team");
    for (unsigned i = 0; i < run.count; i++) {
        GFL_MessageDataLoadStringBuffer(g_PMLSpeciesNamesResident, run.team[i].species, menu->text);
        print_line(menu, 171, 27 + i * 17, 82);
    }
    caption(menu, 6, 159, 81, "Held item");
    if (mon->item) {
        GFL_MessageDataLoadStringBuffer(menu->items, mon->item, menu->text);
        print_line(menu, 88, 159, 160);
    } else {
        caption(menu, 88, 159, 160, "None");
    }
    const char *prompt = run.menu == TAKE ? "A: Take     B: Keep your team" :
                         run.menu == RETURN_RENTAL ? "A: Return     B: Back" :
                         run.count ? "A: Rent     B: Undo" : "A: Rent     B: Cancel";
    caption(menu, 4, 175, 248, prompt);
    BmpWindow_FlushChar(menu->window);
}

static bool open_menu(FactoryMenu *menu, GameSystem *gsys)
{
    GameData *game = GSYS_GetGameData(gsys);
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work || !g_PMLSpeciesNamesResident) return false;
    menu->choices = run.menu == RENT ? run.pool : run.menu == TAKE ? work->trainer.pokemon : run.team;
    menu->count = run.menu == RENT ? 6 : 3;
    menu->first = run.menu == RENT ? 1 : 9;
    if (run.menu == RENT) {
        while (menu->cursor < 5 && clashes(run.team, run.count, run.pool[menu->cursor].species,
                                           run.pool[menu->cursor].item)) menu->cursor++;
    }
    menu->font = MessageBGPrinter_GetFont(Field_GetMessageBGSystem(GSYS_GetField(gsys)));
    menu->art = malloc(sizeof(FactoryArt));
    menu->text = GFL_StringBufCreate(64, HEAPID_GAME_EVENT);
    menu->items = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_ITEM_NAMES, HEAPID_GAME_EVENT);
    menu->moves = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_MOVE_NAMES, HEAPID_GAME_EVENT);
    if (!menu->font || !menu->art || !menu->text || !menu->items || !menu->moves) return false;
    GFL_ArcSystemReadRange(menu->art, 211, ART_FILE, run.menu == RENT ? 0 : sizeof(FactoryArt), sizeof(FactoryArt));
    menu->window = BmpWindow_CreateDynamic(1, 0, 0, 32, 24, 1, TRUE);
    if (!menu->window) return false;
    menu->planes = unwritten_frontier_hide_field();
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kFactoryWideMain);
#endif
    memcpy(menu->previous, (const void *)(HW_BG_PLTT + 32), sizeof(menu->previous));
    GFL_BGSystemUploadStdPalette(1, menu->art->colors, sizeof(menu->art->colors), 32);
    GFLBitmap *bmp = BmpWindow_GetBitmap(menu->window);
    memcpy(bmp->pixels, menu->art->screen, sizeof(menu->art->screen));
    BmpWindow_FlushMap(menu->window);
    GFL_BGSystemSetScriptPaletteNumber(1, 21, 0, 11, 11, 2);
    GFL_BGSystemSetScriptPaletteNumber(1, 0, 11, 32, 9, 3);
    GFL_BGSystemSetScriptPaletteNumber(1, 0, 12, 32, 7, 4);
    GFL_BGSystemSetScriptPaletteNumber(1, 3, 1, 4, 4, 5);
    for (unsigned i = 0; i < menu->count; i++) {
        const BSubwayPokemon *mon = &menu->choices[i];
        if (!unwritten_frontier_icon(menu->window, menu->first + i * 5, 13, 6 + i, mon->species,
                                mon->form, menu->art->colors[3])) return false;
    }
    // Cache the composited icons, so moving the cursor never reopens the archive.
    memcpy(menu->art->screen, bmp->pixels, sizeof(menu->art->screen));
    refresh_menu(menu);
    GFL_BGSystemLoadScript(1);
    return true;
}

static GameEventReturnCode choose_rental(GameEvent *event, u32 *state, void *data)
{
    FactoryMenu *menu = data;
    if (!*state) {
        memset(menu, 0, sizeof(*menu));
        if (open_menu(menu, GameEvent_GetGameSystem(event))) {
            *state = 1;
            return GAMEEVENT_CONTINUE;
        }
    } else {
        unsigned keys = GCTX_HIDGetPressedKeys();
        if (keys & PAD_BUTTON_B) run.selection = CANCEL_CHOICE;
        else if (keys & PAD_BUTTON_A) run.selection = menu->cursor;
        else {
            unsigned next = menu->cursor;
            if (keys & (PAD_KEY_LEFT | PAD_KEY_UP)) next = (next + menu->count - 1) % menu->count;
            else if (keys & (PAD_KEY_RIGHT | PAD_KEY_DOWN)) next = (next + 1) % menu->count;
            if (next != menu->cursor) {
                menu->cursor = next;
                refresh_menu(menu);
            }
            return GAMEEVENT_CONTINUE;
        }
    }
    if (menu->window) {
        BmpWindow_ClearScreenNow(menu->window);
        unwritten_frontier_restore_field(menu->planes);
        GFL_BGSystemUploadStdPalette(1, menu->previous, sizeof(menu->previous), 32);
        BmpWindow_Free(menu->window);
    }
    if (menu->text) GFL_StringBufFree(menu->text);
    if (menu->items) GFL_MessageDataFree(menu->items);
    if (menu->moves) GFL_MessageDataFree(menu->moves);
    free(menu->art);
    run.menu = 0;
    return GAMEEVENT_DONE;
}

u16 unwritten_factory_action(GameSystem *gsys, u16 action, bool *chained)
{
    GameData *game = GSYS_GetGameData(gsys);
    if (action >= RENT && action <= RETURN_RENTAL) {
        GameEvent *event = GSYS_GetNowEvent(gsys);
        if (!event || !chained || run.menu || run.phase != (action == RENT ? SELECTING : SWAPPING) ||
            GFL_ArcSystemGetDataLength(211, ART_FILE) != 2 * sizeof(FactoryArt)) return 0;
        GameEvent *menu = GameEvent_Create(gsys, NULL, choose_rental, sizeof(FactoryMenu));
        if (!menu) return 0;
        run.menu = action;
        run.selection = NO_CHOICE;
        GameEvent_ChainNext(event, menu);
        *chained = true;
        return 1;
    }
    if (action == READ_CHOICE) return run.selection;
    if (action >= 0x23C && action <= 0x23F) return unwritten_factory_record(action - 0x23C).best;
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work) return 0;
    if (action <= 0x233) return start(work, action - 0x230);
    if (action == 0x236) {
        if (run.phase == SWAPPING) return result(game, false);
        run.phase = IDLE;
        return 0;
    }
    if (run.phase == IDLE) return 0;
    if (action == 0x234 && run.phase == READY) return battle(work);
    if (action == 0x235 && run.phase == BATTLING) return result(game, work->stats[7] != 0);
    if (action == 0x237) return run.count;
    if (action == 0x238 && run.phase == SELECTING && run.count) return --run.count;
    if (action == 0x239 && (run.phase == SWAPPING || (run.phase == SELECTING && run.count == 3))) {
        run.phase = READY;
        return 1;
    }
    if (action == 0x23A) return run.record.rooms * 7;
    if (action == 0x23B) return run.opponents[run.round] >= 309;
    if (action >= 0x240 && action < 0x246 && run.phase == SELECTING && run.count < 3) {
        BSubwayPokemon *mon = &run.pool[action - 0x240];
        if (clashes(run.team, run.count, mon->species, mon->item)) return 0;
        run.teamFiles[run.count] = run.poolFiles[action - 0x240];
        run.team[run.count++] = *mon;
        return run.count;
    }
    if (action >= 0x250 && action < 0x25C) {
        unsigned index = action - 0x250;
        if ((index >= 9 && run.phase != SWAPPING) ||
            (index >= 6 && index < 9 && index - 6 >= run.count)) return 0;
        run.focus = index;
        if (index < 6) return run.pool[index].species;
        if (index < 9) return run.team[index - 6].species;
        return work->trainer.pokemon[index - 9].species;
    }
    if (action >= 0x260 && action <= 0x264) {
        unsigned i = run.focus;
        BSubwayPokemon *mon = i < 6 ? &run.pool[i] : i < 9 ? &run.team[i - 6] : &work->trainer.pokemon[i - 9];
        return action == 0x260 ? mon->item : mon->moves[action - 0x261];
    }
    if (action >= 0x270 && action <= 0x278 && run.phase == SWAPPING) {
        unsigned index = action - 0x270;
        run.team[index % 3] = work->trainer.pokemon[index / 3];
        run.teamFiles[index % 3] = run.enemyFiles[index / 3];
        if (run.record.trades < 9999) run.record.trades++;
        run.phase = READY;
        return 1;
    }
    return 0;
}
