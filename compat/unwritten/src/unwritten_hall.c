#include "unwritten_hall.h"
#include "unwritten_frontier_ui.h"
#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"

/* Hall rank board: extend the clean slate-blue architectural wall from col 0 on both wings
 * (col 255 touches the rightmost card shadows; col 0 is pure slate wall + bottom rail). */
static const short kHallWideMain[][8] = {
    WIDE_FILL(WIDE_BG(1), 0, 192, -32, 0, 0),
    WIDE_FILL(WIDE_BG(1), 0, 192, 256, 288, 0),
    WIDE_MOVE(WIDE_BG(1), 0, 192, 0, 256, 0),
};
#endif
#include "unwritten_bw1_offsets.h"
#include "battle/facility/facility_tool.h"
#include "field/event/event_trial_house_work.h"
#include "field/player/player_state.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "gfl/heap/heap.h"
#include "system/game/game_data.h"
#include "system/save_data/save_data_battle_subway.h"
#include "bb2_species_ids.h"
#include "constants/pokemon.h"
#include "pml/pml_pokemon_party.h"
#include "constants/sound.h"
#include "field/map/map.h"
#include "field/menu/menu_message_bg.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/gfl_graphics.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/input/input_key.h"
#include "nitro/hw.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_app_menu_common.h"
#include "system/ui/ui_print_system.h"
#include <stdlib.h>
#include <string.h>

typedef struct {
    u16 bosses[4][2], ranks[10][2];
    u8 bp[19], padding;
    struct { u16 species; u8 first, second; } sets[477];
} HallTables;

_Static_assert(sizeof(HallTables) == 1984, "Reforged Hall table layout");

static struct {
    HallTables data;
    unsigned mode, first, species, level, type, enemy, round, award, cursor, selection;
} hall;

u16 unwritten_hall_enemy_level(GameData *game, PokemonParty *party)
{
    if (!hall.enemy || PlayerState_GetZoneID(GameData_GetPlayerState(game)) != UNWRITTEN_SINNOH_ZONE_BASE + 563)
        return 0;
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    return work && party == work->party ? hall.enemy : 0;
}

static void reset(UnwrittenHallRecord *record)
{
    record->wins = 0;
    memset(record->ranks, 0, sizeof(record->ranks));
}

static u16 select_member(GameData *game, TrialHouseWork *work, unsigned slot)
{
    PokemonParty *party = GameData_GetParty(game);
    if (slot >= (unsigned)PokemonParty_GetPkmCount(party)) return 0;
    PartyPkm *mon = PokemonParty_GetPkm(party, slot);
    if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return 0;
    unsigned level = PokemonParty_GetLevel(mon);
    unsigned species = bb2_rom_species_to_national_dex(PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL));
    if (level < 30 || !species || species > 1025) return 0;
    if (hall.species && (hall.first == slot || hall.species != species)) return 0;
    if (!PokemonParty_AddPkm(work->party, mon)) return 0;
    if (level > hall.level) hall.level = level;
    hall.first = slot;
    hall.species = species;
    if ((unsigned)PokemonParty_GetPkmCount(work->party) < work->capacity) return 2;
    UnwrittenHallRecord *r = unwritten_hall_record(hall.mode);
    return r->wins && r->species != species ? 3 : 1;
}

static u16 battle(TrialHouseWork *work, UnwrittenHallRecord *r, unsigned type)
{
    unsigned rank = r->ranks[type];
    if (rank >= 10 || hall.enemy || (unsigned)PokemonParty_GetPkmCount(work->party) != work->capacity) return 0;
    bool boss = !hall.mode && (r->wins == 49 || r->wins == 169);
    const u16 *range = hall.data.ranks[rank];
    if (boss) {
        unsigned tier = 3;
        if (r->wins == 49) {
            for (unsigned i = 0; i < 477; i++) {
                if (hall.data.sets[i].species != hall.species) continue;
                tier = (i >= 154) + (i >= 270) + (i >= 375);
                break;
            }
        }
        range = hall.data.bosses[tier];
    }
    unsigned set = 0, count = 0, wanted = type + (type >= 9);
    for (unsigned i = range[0]; i <= range[1]; i++) {
        if (hall.data.sets[i-1].species == hall.species) continue;
        if (!boss && hall.data.sets[i-1].first != wanted && hall.data.sets[i-1].second != wanted) continue;
        if (!GFL_RandomLCAlt(++count)) set = i;
    }
    if (!set) return 0;
    unsigned id = boss ? 307 + (r->wins == 169) : GFL_RandomLCAlt(300);
    void *pool = BattleInst_MakeRomTrainer(&work->trainer, 212, 329 + id, 15, work->heapId);
    GFL_HeapFree(pool);
    for (unsigned i = 0; i < work->capacity; i++) {
        u32 seed = GFL_RandomLCAlt(65536) | (GFL_RandomLCAlt(65536) << 16);
        BattleInst_MakeRomPokemon(&work->trainer.pokemon[i], 211, 2610 + set, seed, 0,
                                  boss ? 31 : 8 + 2 * rank, i, FALSE, work->heapId);
    }
    unsigned other = 0;
    for (unsigned i = 0; i < 17; i++) other += i != type && r->ranks[i] != 0;
    unsigned scale = hall.level / 10;
    unsigned level = hall.level - 3 * scale + (rank * scale * 2 + 4) / 5 + other / 2;
    hall.enemy = boss || level > hall.level ? hall.level : level;
    hall.type = type;
    PokemonParty_RecoverAll(work->party);
    work->stats[7] = 0;
    return boss ? 2 : 1;
}

static bool load_tables(void)
{
    if (GFL_ArcSystemGetDataLength(211, 2610) != sizeof(hall.data)) return false;
    GFL_ArcSystemRead(&hall.data, 211, 2610);
    return true;
}

// The species, streak and ranks already live in the Hall record. Reject a checkpoint
// if that record changed while the challenge was suspended.
enum { HALL_PROGRESS = offsetof(UnwrittenHallRecord, best) };
_Static_assert(HALL_PROGRESS <= sizeof(((UnwrittenFrontierRest *)0)->payload), "Hall checkpoint");

bool unwritten_hall_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest)
{
    if (hall.enemy || hall.round < 1 || hall.round >= 10 ||
        PokemonParty_GetPkmCount(work->party) != 1 + (int)hall.mode) return false;
    UnwrittenHallRecord *r = unwritten_hall_record(hall.mode);
    if (!r || r->species != hall.species || !r->wins) return false;
    rest->mode = hall.mode;
    rest->round = hall.round;
    memcpy(rest->payload, r, HALL_PROGRESS);
    return true;
}

bool unwritten_hall_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest)
{
    if (rest->mode > 1 || rest->round < 1 || rest->round >= 10 ||
        PokemonParty_GetPkmCount(work->party) != 1 + rest->mode) return false;
    UnwrittenHallRecord *r = unwritten_hall_record(rest->mode);
    if (!r || !r->species || !r->wins || memcmp(rest->payload, r, HALL_PROGRESS)) return false;
    unsigned level = 0;
    for (unsigned i = 0; i <= rest->mode; i++) {
        PartyPkm *mon = PokemonParty_GetPkm(work->party, i);
        if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL) ||
            bb2_rom_species_to_national_dex(PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL)) != r->species)
            return false;
        unsigned current = PokemonParty_GetLevel(mon);
        if (current < 30 || current > 100) return false;
        if (current > level) level = current;
    }
    if (!load_tables()) return false;
    work->capacity = 1 + rest->mode;
    hall.mode = rest->mode;
    hall.round = rest->round;
    hall.species = r->species;
    hall.level = level;
    hall.cursor = hall.selection = hall.enemy = hall.award = 0;
    return true;
}

// The stripes on Reforged's board are in elemental order. The saved ranks
// and the Gen 5 type icon archive use the battle engine's order.
static const u8 hallTypes[17] = {
    0, 9, 10, 12, 11, 14, 1, 3, 4, 2, 13, 6, 5, 7, 15, 16, 8
};

enum { HALL_BG = 1, HALL_ICONS = 4, HALL_BACK = 17, HALL_ART = 3092 };

typedef struct {
    u16 palette[3][16];
    u8 screen[768 * 32];
    u8 cursor[40 * 32];
} HallArt;

_Static_assert(sizeof(HallArt) == 25952, "Packed Reforged Hall board");

typedef struct {
    HallArt *art;
    BmpWindow *window;
    int planes;
    u16 previous[6][16];
    unsigned delay;
} HallBoard;

static bool hall_labels(GameSystem *gsys, GFLBitmap *bmp, const UnwrittenHallRecord *record)
{
    Field *field = GSYS_GetField(gsys);
    FieldMessageBG *messages = field ? Field_GetMessageBGSystem(field) : NULL;
    Font *font = messages ? MessageBGPrinter_GetFont(messages) : NULL;
    if (!font) return false;
    StringBuf *text = GFL_StringBufCreate(24, HEAPID_GAME_EVENT);
    if (!text) return false;
    for (unsigned i = 0; i < 19; i++) {
        unsigned center, top;
        u16 words[24];
        if (i < HALL_BACK) {
            unsigned rank = record->ranks[hallTypes[i]];
            unsigned n = 0;
            if (rank >= 10) words[n++] = '1';
            words[n++] = '0' + rank % 10;
            words[n] = 0xFFFF;
            center = 34 + i % 4 * 64;
            top = 2 + i / 4 * 36;
        } else {
            const char *label = i == HALL_BACK ? "B Back" : "Choose a type";
            unsigned n = 0;
            while (label[n]) {
                words[n] = label[n];
                n++;
            }
            words[n] = 0xFFFF;
            center = i == HALL_BACK ? 224 : 128;
            top = i == HALL_BACK ? 160 : 156;
        }
        GFL_StringBufLoadString(text, words);
        unsigned width = GFL_FontGetBlockWidth(text, font, 0);
        GFL_TextRendererDrawToBitmapEx(bmp, center - width / 2, top, text, font,
                                       PRINT_COLOR(14, i < HALL_BACK ? 12 : 5, 0));
    }
    GFL_StringBufFree(text);
    return true;
}

static bool hall_icons(GFLBitmap *bmp, ArcTool *arc, u16 palettes[3][16])
{
    NNSG2dPaletteData *palette = NULL;
    void *file = GFL_G2DIOReadNCLRArc(arc, AppMenuCommon_GetTypeIconPaletteFile(),
                                      &palette, HEAPID_GAME_EVENT);
    if (!file) return false;
    bool valid = palette && palette->pRawData && palette->szByte >= 96;
    if (valid) memcpy(palettes, palette->pRawData, 96);
    GFL_HeapFree(file);
    if (!valid) return false;
    for (unsigned i = 0; i < HALL_BACK; i++) {
        NNSG2dCharacterData *ch = NULL;
        unsigned id = AppMenuCommon_GetTypeIconCharFile(hallTypes[i]);
        file = GFL_G2DIOReadOBJNCGRArc(arc, id, FALSE, &ch, HEAPID_GAME_EVENT);
        if (!file) return false;
        valid = ch && ch->pRawData && ch->szByte >= 256 &&
                AppMenuCommon_GetTypeIconPaletteIndex(hallTypes[i]) < 3;
        if (valid) {
            GFLBitmap icon = { ch->pRawData, 32, 16, 32, GFL_BITMAP_WRAPPED };
            GFL_BitmapCopyArea(&icon, bmp, 0, 0, 16 + i % 4 * 64, 16 + i / 4 * 36, 32, 16, 0);
        }
        GFL_HeapFree(file);
        if (!valid) return false;
    }
    return true;
}

static void draw_cursor(HallBoard *board)
{
    GFLBitmap *bmp = BmpWindow_GetBitmap(board->window);
    GFLBitmap rim = { board->art->cursor, 64, 40, 32, GFL_BITMAP_WRAPPED };
    unsigned x = hall.cursor == HALL_BACK ? 192 : hall.cursor % 4 * 64;
    memcpy(bmp->pixels, board->art->screen, sizeof(board->art->screen));
    GFL_BitmapCopyArea(&rim, bmp, 0, 0, x, 36 * (hall.cursor / 4), 64, 40, 0);
    BmpWindow_FlushChar(board->window);
}

static bool hall_open(GameSystem *gsys, HallBoard *board)
{
    if (GFL_ArcSystemGetDataLength(211, HALL_ART) != sizeof(HallArt)) return false;
    HallArt *art = malloc(sizeof(*art));
    if (!art) return false;
    GFL_ArcSystemRead(art, 211, HALL_ART);
    GFLBitmap bmp = { art->screen, 256, 192, 32, GFL_BITMAP_WRAPPED };
    u16 palettes[3][16];
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), HEAPID_GAME_EVENT);
    bool ok = arc && hall_icons(&bmp, arc, palettes);
    if (arc) GFL_ArcToolFree(arc);
    if (!ok || !hall_labels(gsys, &bmp, unwritten_hall_record(hall.mode))) {
        free(art);
        return false;
    }
    board->window = BmpWindow_CreateDynamic(1, 0, 0, 32, 24, HALL_BG, TRUE);
    if (!board->window) {
        free(art);
        return false;
    }
    board->art = art;
    board->delay = 6;
    board->planes = unwritten_frontier_hide_field();
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kHallWideMain);
#endif
    memcpy(board->previous, (const void *)(HW_BG_PLTT + HALL_BG * 32), sizeof(board->previous));
    // Alternate rows of badges end halfway through an 8x8 tile. The two
    // unused icon colors carry the card edge and cursor through that tile.
    for (unsigned i = 0; i < 3; i++) {
        palettes[i][12] = art->palette[0][12];
        palettes[i][13] = art->palette[0][13];
    }
    GFL_BGSystemUploadStdPalette(1, art->palette, sizeof(art->palette), HALL_BG * 32);
    GFL_BGSystemUploadStdPalette(1, palettes, sizeof(palettes), HALL_ICONS * 32);
    BmpWindow_FlushMap(board->window);
    for (unsigned i = 0; i < HALL_BACK; i++) {
        unsigned x = i % 4 * 8, y = 16 + i / 4 * 36;
        unsigned bank = AppMenuCommon_GetTypeIconPaletteIndex(hallTypes[i]);
        unsigned rows = (y % 8) ? 3 : 2;
        GFL_BGSystemSetScriptPaletteNumber(1, x, y / 8, 1, rows, HALL_BG + i / 6);
        GFL_BGSystemSetScriptPaletteNumber(1, x + 2, y / 8, 4, rows, HALL_ICONS + bank);
    }
    draw_cursor(board);
    GFL_BGSystemLoadScript(1);
    return true;
}

static unsigned next_cell(unsigned pos, u32 keys)
{
    unsigned col = pos % 4;
    if (keys & (PAD_KEY_LEFT | PAD_KEY_RIGHT)) {
        if (pos >= 16) return pos == 16 ? HALL_BACK : 16;
        return pos - col + (col + (keys & PAD_KEY_LEFT ? 3 : 1)) % 4;
    }
    if (keys & PAD_KEY_UP) {
        if (pos >= 16) return pos == 16 ? 12 : 15;
        return pos < 4 ? 16 + col / 2 : pos - 4;
    }
    if (keys & PAD_KEY_DOWN) {
        if (pos >= 16) return pos == 16 ? 0 : 3;
        return pos >= 12 ? 16 + col / 2 : pos + 4;
    }
    return pos;
}

static GameEventReturnCode hall_board(GameEvent *event, u32 *state, void *data)
{
    HallBoard *board = data;
    if (!*state) {
        if (!hall_open(GameEvent_GetGameSystem(event), board)) return GAMEEVENT_DONE;
        *state = 1;
    } else if (board->delay) {
        board->delay--;
    } else {
        u32 press = GCTX_HIDGetPressedKeys();
        if (press & (PAD_BUTTON_A | PAD_BUTTON_B)) {
            hall.selection = 18;
            if (!(press & PAD_BUTTON_B) && hall.cursor < HALL_BACK) {
                unsigned type = hallTypes[hall.cursor];
                hall.selection = unwritten_hall_record(hall.mode)->ranks[type] >= 10 ? 19 : type + 1;
            }
            GFL_SoundSEPlay(SEQ_SE_SELECT1);
            BmpWindow_ClearScreenNow(board->window);
            unwritten_frontier_restore_field(board->planes);
            GFL_BGSystemUploadStdPalette(1, board->previous, sizeof(board->previous), HALL_BG * 32);
            BmpWindow_Free(board->window);
            free(board->art);
            return GAMEEVENT_DONE;
        }
        unsigned pos = next_cell(hall.cursor, GCTX_HIDGetTypedKeys());
        if (pos != hall.cursor) {
            hall.cursor = pos;
            GFL_SoundSEPlay(SEQ_SE_SELECT1);
            draw_cursor(board);
        }
    }
    return GAMEEVENT_CONTINUE;
}

u16 unwritten_hall_action(GameSystem *gsys, u16 action, bool *chained)
{
    GameData *game = GSYS_GetGameData(gsys);
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work) return 0;
    if (action == 0x280 || action == 0x281) {
        if (!load_tables()) return 0;
        hall.mode = action - 0x280;
        hall.cursor = hall.selection = hall.award = hall.enemy = hall.species = hall.level = hall.round = 0;
        TrialHouse_SetBattleMode(work, hall.mode);
        work->capacity = 1 + hall.mode;
        PokemonParty_InitCore(work->party, work->capacity);
        return 1;
    }
    if (action >= 0x282 && action <= 0x287) return select_member(game, work, action - 0x282);
    UnwrittenHallRecord *r = unwritten_hall_record(hall.mode);
    if (action == 0x288 && hall.species) {
        if (r->species != hall.species) reset(r);
        r->species = hall.species;
        return r->wins;
    }
    if (action == 0x289) return unwritten_hall_best(r, hall.species);
    if (action == 0x28A) return r->prints;
    if (action == 0x28D) return hall.award;
    if (action == 0x28B) {
        if (hall.round) reset(r);
        hall.enemy = 0;
        return 0;
    }
    if (action == 0x28E) {
        GameEvent *parent = GSYS_GetNowEvent(gsys);
        hall.selection = 0;
        if (!parent || !chained || !r || !hall.species || hall.enemy) return 0;
        GameEvent *board = GameEvent_Create(gsys, NULL, hall_board, sizeof(HallBoard));
        if (!board) return 0;
        GameEvent_ChainNext(parent, board);
        *chained = true;
        return 1;
    }
    if (action == 0x28F) {
        u16 selection = hall.selection;
        hall.selection = 0;
        return selection;
    }
    if (action >= 0x2B0 && action <= 0x2C0) return battle(work, r, action - 0x2B0);
    if (action != 0x28C || !hall.enemy) return 0;
    hall.enemy = 0;
    if (!work->stats[7]) {
        reset(r);
        return 0;
    }
    r->ranks[hall.type]++;
    unwritten_hall_note_win(r);
    if (++hall.round < 10) return 0xFF;
    unsigned room = r->wins / 10;
    unsigned bp = hall.data.bp[room < 18 ? room : 18];
    if (!hall.mode && (r->wins == 50 || r->wins == 170)) {
        unsigned print = r->wins == 50 ? 1 : 2;
        if (!(r->prints & print)) hall.award = print;
        r->prints |= print;
        bp = 20;
    }
    unsigned i = 0;
    while (i < 17 && r->ranks[i] == 10) i++;
    if (i == 17) memset(r->ranks, 0, sizeof(r->ranks));
    BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), bp);
    return bp;
}
