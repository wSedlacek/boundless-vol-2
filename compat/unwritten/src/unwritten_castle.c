#include "unwritten_castle.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_frontier_ui.h"
#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"

/* Castle service board: repeat the 16px purple tapestry across upper wings
 * and widen the lower gold filigree frame cleanly out to -32..288. */
static const short kCastleWideMain[][8] = {
    WIDE_COPY(WIDE_BG(1), 0, 80, 8, 24, -40),
    WIDE_COPY(WIDE_BG(1), 0, 80, 8, 24, -24),
    WIDE_COPY(WIDE_BG(1), 0, 80, 232, 248, 24),
    WIDE_COPY(WIDE_BG(1), 0, 80, 232, 248, 40),
    WIDE_MOVE(WIDE_BG(1), 0, 80, 0, 256, 0),
    WIDE_MOVE(WIDE_BG(1), 80, 192, 0, 8, -32),
    WIDE_COPY(WIDE_BG(1), 80, 192, 8, 24, -32),
    WIDE_COPY(WIDE_BG(1), 80, 192, 8, 24, -16),
    WIDE_MOVE(WIDE_BG(1), 80, 192, 8, 248, 0),
    WIDE_COPY(WIDE_BG(1), 80, 192, 232, 248, 16),
    WIDE_COPY(WIDE_BG(1), 80, 192, 232, 248, 32),
    WIDE_MOVE(WIDE_BG(1), 80, 192, 248, 256, 32),
};
#endif
#include "constants/arc.h"
#include "constants/sound.h"
#include "nitro/hw.h"
#include "gfl/gfl_graphics.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/input/input_key.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_gf_font.h"
#include "system/ui/ui_print_system.h"
#include "battle/facility/facility_tool.h"
#include "constants/pokemon.h"
#include "field/event/event_trial_house_work.h"
#include "field/player/player_state.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "gfl/heap/heap.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/save_data/save_data_battle_subway.h"
#include "tournament/battle_subway/battle_subway_script.h"
#include <string.h>

typedef struct {
    u16 trainers[8][2][2];
    u8 bp[9], padding;
    u16 itemCount[3], heal[3], berryCount[3], upgrade[3][3];
    u16 items[27], prices[27], berries[32], berryPrices[32];
} CastleTables;

_Static_assert(sizeof(CastleTables) == 346, "Reforged Castle tables");

enum { IDLE, NEXT, PREP, BATTLE, RESULT };
enum { POOR, OK, LOCKED, NO_EFFECT, MAXED };

static struct {
    CastleTables data;
    UnwrittenCastleRecord record;
    PokemonParty *party;
    BattleSetup *setup;
    unsigned phase, mode, round, slot, earned, page, choice;
    u16 opponents[7], stats[6];
    u8 level[3], known[3];
} run;

static unsigned get(PartyPkm *p, unsigned field)
{
    return PokemonParty_GetParam(p, field, NULL);
}

static unsigned pp(PartyPkm *p, unsigned field)
{
    unsigned total = 0;
    for (unsigned i = 0; i < 4; i++) total += get(p, field + i);
    return total;
}

static bool darach(void)
{
    return run.round < 7 && run.opponents[run.round] >= 313;
}

static void add_points(unsigned amount)
{
    unsigned value = run.record.points + amount;
    run.record.points = value > 9999 ? 9999 : value;
}

static bool pay(unsigned price)
{
    if (price > run.record.points) return false;
    run.record.points -= price;
    return true;
}

static unsigned rank(unsigned service)
{
    return 1 + ((run.record.upgrades >> (2 * service)) & 3);
}

static unsigned upgrade_price(unsigned service)
{
    unsigned current = rank(service);
    return current >= (service == 2 ? 2 : 3) ? 0 : run.data.upgrade[service][current];
}

typedef struct {
    UnwrittenCastleRecord record;
    struct { u16 hp, item; u8 pp[4]; } members[3];
} CastleRest;

_Static_assert(sizeof(CastleRest) <= sizeof(((UnwrittenFrontierRest *)0)->payload), "Castle rest payload");

bool unwritten_castle_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest)
{
    if (!work || !rest || run.phase != NEXT || !run.round || run.round >= 7 ||
        work->party != run.party || PokemonParty_GetPkmCount(work->party) != 3) return false;
    CastleRest saved = { .record = run.record };
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *p = PokemonParty_GetPkm(work->party, i);
        saved.members[i].hp = get(p, PKM_PARAM_HP);
        saved.members[i].item = get(p, PKM_PARAM_ITEM);
        for (unsigned j = 0; j < 4; j++)
            saved.members[i].pp[j] = get(p, PKM_PARAM_MOVE1_PP + j);
    }
    rest->mode = run.mode;
    rest->round = run.round;
    memcpy(rest->trainers, run.opponents, sizeof(run.opponents));
    memcpy(rest->payload, &saved, sizeof(saved));
    UnwrittenCastleRecord record = unwritten_castle_record(run.mode);
    record.best = run.record.best;
    unwritten_castle_store(run.mode, record);
    return true;
}

static bool start(TrialHouseWork *work, unsigned mode, const UnwrittenFrontierRest *rest)
{
    memset(&run, 0, sizeof(run));
    if (!work || !work->party || mode > 1 || PokemonParty_GetPkmCount(work->party) != 3 ||
        GFL_ArcSystemGetDataLength(211, 3088) != sizeof(run.data)) return false;
    GFL_ArcSystemRead(&run.data, 211, 3088);
    run.mode = mode;
    CastleRest saved = {0};
    if (rest) {
        memcpy(&saved, rest->payload, sizeof(saved));
        run.round = rest->round;
        run.record = saved.record;
    } else {
        run.record = unwritten_castle_record(mode);
    }
    if (run.record.points > 9999 || run.record.rooms > 9999 / 7 || run.record.best > 9999 ||
        run.record.upgrades > 31 || rank(0) > 3 || rank(1) > 3 || rank(2) > 2) return false;
    unsigned room = run.record.rooms;
    for (unsigned i = 0; i < 7; i++) {
        if (i == 6 && !mode && (room == 2 || room == 6)) {
            run.opponents[i] = room == 2 ? 313 : 314;
            if (rest && run.opponents[i] != rest->trainers[i]) return false;
            continue;
        }
        const u16 *range = run.data.trainers[room < 7 ? room : 7][i == 6];
        if (range[1] >= 300 || range[1] <= range[0] + 6) return false;
        unsigned id = rest ? rest->trainers[i] : range[0] + GFL_RandomLCAlt(range[1] - range[0]);
        if (id < range[0] || id >= range[1]) return false;
        for (unsigned j = 0; j < i; ) {
            if (run.opponents[j++] != id) continue;
            if (rest) return false;
            id = id + 1 == range[1] ? range[0] : id + 1;
            j = 0;
        }
        run.opponents[i] = id;
    }
    work->battleType = mode;
    work->capacity = 3;
    run.party = work->party;
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *p = PokemonParty_GetPkm(run.party, i);
        PokemonParty_SetParam(p, PKM_PARAM_ITEM, 0);
        if (get(p, PKM_PARAM_LEVEL) > 50) setLevel(p, 50);
        PokemonParty_Recover(p);
        if (!rest) continue;
        if (!saved.members[i].hp || saved.members[i].hp > get(p, PKM_PARAM_MAX_HP) ||
            saved.members[i].item > 327) return false;
        PokemonParty_SetParam(p, PKM_PARAM_HP, saved.members[i].hp);
        PokemonParty_SetParam(p, PKM_PARAM_ITEM, saved.members[i].item);
        for (unsigned j = 0; j < 4; j++) {
            if (saved.members[i].pp[j] > get(p, PKM_PARAM_MOVE1_MAX_PP + j)) return false;
            PokemonParty_SetParam(p, PKM_PARAM_MOVE1_PP + j, saved.members[i].pp[j]);
        }
    }
    if (!rest) add_points(10);
    run.phase = NEXT;
    return true;
}

bool unwritten_castle_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest)
{
    return rest && rest->facility == 4 && rest->round > 0 && rest->round < 7 &&
           start(work, rest->mode, rest);
}

static unsigned next_opponent(TrialHouseWork *work)
{
    if (run.phase != NEXT || run.round >= 7) return 0;
    unsigned id = run.opponents[run.round];
    u16 *pool = BattleInst_MakeRomTrainer(&work->trainer, 212, 329 + id, 15, work->heapId);
    BattleInst_MakeRomTeam(pool, id, work->trainer.pokemon, 3, 211, NULL, NULL, NULL,
                           NULL, BattleSubwayScript_GetMonIv(id), work->heapId);
    GFL_HeapFree(pool);
    memset(run.level, 50, sizeof(run.level));
    memset(run.known, 0, sizeof(run.known));
    run.earned = 0;
    run.phase = PREP;
    return run.round + 1;
}

void unwritten_castle_prepare(GameData *game, PokemonParty *party, BattleSetup *setup)
{
    if (run.phase != BATTLE || run.party != party ||
        PlayerState_GetZoneID(GameData_GetPlayerState(game)) != UNWRITTEN_SINNOH_ZONE_BASE + 564) return;
    run.setup = setup;
    unsigned rooms = run.record.rooms;
    setup->trainers[1]->aiFlags = 0x80 | (darach() || rooms >= 4 ? 7 : rooms >= 2 ? 1 : 0);
    // Trial House normally scales every entry to Lv. 50. Castle only caps higher levels.
    PokemonParty_InitCore(setup->party[0], 6);
    for (unsigned i = 0; i < 3; i++) {
        PokemonParty_AddPkm(setup->party[0], PokemonParty_GetPkm(party, i));
        if (run.level[i] != 50) setLevel(PokemonParty_GetPkm(setup->party[1], i), run.level[i]);
    }
    PokemonParty_RecoverAll(setup->party[1]);
}

bool unwritten_castle_carries_party(const BattleSetup *setup)
{
    return run.phase == BATTLE && setup && run.setup == setup;
}

void unwritten_castle_finish(PokemonParty *party, BattleSetup *setup)
{
    if (run.party != party || !unwritten_castle_carries_party(setup)) return;
    run.setup = NULL;
    run.phase = RESULT;
    if (!setup->won) return;
    int spent = 0;
    unsigned points = 0;
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *before = PokemonParty_GetPkm(party, i);
        PartyPkm *after = PokemonParty_GetPkm(setup->party[0], i);
        unsigned hp = get(after, PKM_PARAM_HP), max = get(after, PKM_PARAM_MAX_HP);
        if (hp) {
            points += 3 + (hp == max ? 3 : hp >= max / 2 ? 2 : 1);
            if (!get(after, PKM_PARAM_STATUS)) points++;
        }
        if (run.level[i] == 55) points += 7;
        spent += (int)pp(before, PKM_PARAM_MOVE1_PP) - (int)pp(after, PKM_PARAM_MOVE1_PP);
        PokemonParty_SetParam(before, PKM_PARAM_HP, hp ? hp : 1);
        PokemonParty_SetParam(before, PKM_PARAM_STATUS, 0);
        PokemonParty_SetParam(before, PKM_PARAM_ITEM, get(after, PKM_PARAM_ITEM));
        for (unsigned j = 0; j < 4; j++)
            PokemonParty_SetParam(before, PKM_PARAM_MOVE1_PP + j, get(after, PKM_PARAM_MOVE1_PP + j));
    }
    points += spent <= 5 ? 8 : spent <= 10 ? 6 : spent <= 15 ? 4 : 0;
    run.earned = points ? points : 1;
    add_points(run.earned);
}

static unsigned end_round(GameData *game, bool win)
{
    if (!win) {
        run.record.rooms = run.record.points = run.record.upgrades = 0;
        unwritten_castle_store(run.mode, run.record);
        run.phase = IDLE;
        return 0;
    }
    bool boss = darach();
    unsigned wins = run.record.rooms * 7 + ++run.round;
    if (wins > run.record.best) run.record.best = wins > 9999 ? 9999 : wins;
    if (run.round < 7) {
        run.phase = NEXT;
        return 1;
    }
    if (run.record.rooms < 9999 / 7) run.record.rooms++;
    unsigned bp = boss ? 20 : run.data.bp[run.record.rooms < 8 ? run.record.rooms : 8];
    unwritten_castle_store(run.mode, run.record);
    BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), bp);
    run.phase = IDLE;
    return boss ? wins : bp;
}

static unsigned heal(PartyPkm *p, unsigned kind)
{
    if (rank(0) <= kind) return LOCKED;
    unsigned max = get(p, PKM_PARAM_MAX_HP);
    if ((kind == 1 || get(p, PKM_PARAM_HP) == max) &&
        (kind == 0 || pp(p, PKM_PARAM_MOVE1_PP) == pp(p, PKM_PARAM_MOVE1_MAX_PP))) return NO_EFFECT;
    if (!pay(run.data.heal[kind])) return POOR;
    if (kind != 1) PokemonParty_SetParam(p, PKM_PARAM_HP, max);
    if (kind != 0) PokemonParty_PPRecover(p);
    return OK;
}

static const u8 scout_costs[] = {1, 2, 5, 1, 15};

static unsigned scout(unsigned kind)
{
    if (kind == 2 && rank(2) < 2) return LOCKED;
    unsigned slot = run.slot;
    if (kind < 3) {
        if (run.known[slot] & (1 << kind)) return OK;
        if (!pay(scout_costs[kind])) return POOR;
        run.known[slot] |= 1 << kind;
    } else {
        if (run.level[slot] == (kind == 3 ? 55 : 45)) return NO_EFFECT;
        if (!pay(scout_costs[kind])) return POOR;
        run.level[slot] += kind == 3 ? 5 : -5;
    }
    return OK;
}

static unsigned rent(PartyPkm *p, unsigned row)
{
    unsigned tier = rank(1) - 1;
    bool item = row >= 32;
    if (item) row -= 32;
    if (item ? (!tier || row >= run.data.itemCount[tier]) : row >= run.data.berryCount[tier]) return LOCKED;
    if (!pay(item ? run.data.prices[row] : run.data.berryPrices[row])) return POOR;
    PokemonParty_SetParam(p, PKM_PARAM_ITEM, item ? run.data.items[row] : run.data.berries[row]);
    return OK;
}

enum { DESK, TEAM, FOE, MEMBER, INSPECT };
enum { BACKDROP = 1, TEXT_BANK, SELECTED_BANK, ICON_BANK };

typedef struct {
    BmpWindow *window;
    int planes;
    u16 previous[6][16];
    unsigned row;
} ServiceBoard;

static void append_text(StringBuf *line, const char *label)
{
    while (*label) GFL_StringBufAppend(line, (u8)*label++);
}

static void append_number(StringBuf *line, unsigned n)
{
    if (n >= 10) append_number(line, n / 10);
    GFL_StringBufAppend(line, '0' + n % 10);
}

static void print_label(ServiceBoard *board, Font *font, StringBuf *line, int cx, int y)
{
    int width = GFL_FontGetBlockWidth(line, font, 0);
    GFL_TextRendererDrawToBitmapEx(BmpWindow_GetBitmap(board->window), cx - width / 2, y,
                                   line, font, PRINT_COLOR(5, 14, 0));
    GFL_StringBufClear(line);
}

static void service_labels(ServiceBoard *board, Font *font, StringBuf *line)
{
    static const char *const rows[][6] = {
        { "Fight", "Team", "Opponent", "Pass", "Rank up", "Retire" },
        { NULL, NULL, NULL, "Rank up", "Opponent", "Back" },
        { NULL, NULL, NULL, "Rank up", "Team", "Back" },
        { "Check", "Restore", "Rent Berry", "Rent item", "Rank up", "Back" },
        { "Identify", "Stats", "Moves", "Lv. +5", "Lv. -5", "Back" },
    };
    unsigned page = run.page;
    bool foe = page == FOE || page == INSPECT;
    if (page == DESK) {
        append_text(line, "Battle ");
        append_number(line, run.round + 1);
        append_text(line, " of 7");
    } else if (page == MEMBER) {
        PokemonParty_GetParam(PokemonParty_GetPkm(run.party, run.slot), PKM_PARAM_NICKNAME, line);
    } else if (page == INSPECT) {
        append_text(line, "Opponent ");
        append_number(line, run.slot + 1);
    } else {
        append_text(line, foe ? "Opponent" : "Your team");
    }
    print_label(board, font, line, 94, 7);
    append_number(line, run.record.points);
    append_text(line, " CP");
    print_label(board, font, line, 184, 7);
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *p = PokemonParty_GetPkm(run.party, i);
        if (foe) {
            if (!(run.known[i] & 1)) {
                append_text(line, "?");
                print_label(board, font, line, 64 + 64 * i, 30);
            }
            append_text(line, "Lv. ");
            append_number(line, run.level[i]);
        } else {
            append_number(line, get(p, PKM_PARAM_HP));
            append_text(line, "/");
            append_number(line, get(p, PKM_PARAM_MAX_HP));
        }
        print_label(board, font, line, 64 + 64 * i, 55);
    }
    for (unsigned row = 0; row < 6; row++) {
        int y = 88 + row * 16;
        if (rows[page][row]) {
            append_text(line, rows[page][row]);
        } else {
            append_number(line, row + 1);
            append_text(line, "   ");
            if (foe) {
                append_text(line, "Lv. ");
                append_number(line, run.level[row]);
            } else {
                print_label(board, font, line, 52, y);
                PokemonParty_GetParam(PokemonParty_GetPkm(run.party, row), PKM_PARAM_NICKNAME, line);
            }
        }
        unsigned price = 0;
        if (page == DESK && row == 3) price = 50;
        if (page == INSPECT && row < 5 && !(run.known[run.slot] & (1u << row)))
            price = scout_costs[row];
        print_label(board, font, line, price ? 98 : 128, y);
        if (price) {
            append_number(line, price);
            append_text(line, " CP");
            print_label(board, font, line, 188, y);
        }
    }
}

static void close_board(ServiceBoard *board)
{
    BmpWindow_ClearScreenNow(board->window);
    unwritten_frontier_restore_field(board->planes);
    GFL_BGSystemUploadStdPalette(1, board->previous, sizeof(board->previous), BACKDROP * 32);
    BmpWindow_Free(board->window);
}

static void highlight(ServiceBoard *board, unsigned next)
{
    GFL_BGSystemSetScriptPaletteNumber(1, 4, 11 + 2 * board->row, 24, 2, TEXT_BANK);
    board->row = next;
    GFL_BGSystemSetScriptPaletteNumber(1, 4, 11 + 2 * board->row, 24, 2, SELECTED_BANK);
    GFL_BGSystemLoadScript(1);
}

static bool open_board(ServiceBoard *board, TrialHouseWork *work)
{
    u16 palette[3][16];
    if (!work || run.party != work->party || GFL_ArcSystemGetDataLength(211, 3094) != sizeof(palette) + 768 * 32)
        return false;
    board->window = BmpWindow_CreateDynamic(1, 0, 0, 32, 24, BACKDROP, TRUE);
    if (!board->window) return false;
    board->row = 0;
    board->planes = unwritten_frontier_hide_field();
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kCastleWideMain);
#endif
    memcpy(board->previous, (const void *)(HW_BG_PLTT + BACKDROP * 32), sizeof(board->previous));
    GFL_ArcSystemReadRange(palette, 211, 3094, 0, sizeof(palette));
    GFL_ArcSystemReadRange(BmpWindow_GetBitmap(board->window)->pixels, 211, 3094, sizeof(palette), 768 * 32);
    GFL_BGSystemUploadStdPalette(1, palette, sizeof(palette), BACKDROP * 32);
    BmpWindow_FlushMap(board->window);
    GFL_BGSystemSetScriptPaletteNumber(1, 5, 1, 22, 8, TEXT_BANK);
    GFL_BGSystemSetScriptPaletteNumber(1, 4, 11, 24, 12, TEXT_BANK);
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *p = PokemonParty_GetPkm(run.party, i);
        bool foe = run.page == FOE || run.page == INSPECT;
        if (foe && !(run.known[i] & 1)) continue;
        unsigned species = foe ? work->trainer.pokemon[i].species : get(p, PKM_PARAM_SPECIES);
        unsigned form = foe ? work->trainer.pokemon[i].form : get(p, PKM_PARAM_FORM);
        if (!unwritten_frontier_icon(board->window, 6 + 8 * i, 3, ICON_BANK + i, species, form, palette[1])) {
            close_board(board);
            return false;
        }
    }

    Font *font = GFL_FontCreate(ARCID_FONT, 0, 0, FALSE, HEAPID_GAME_EVENT);
    StringBuf *line = GFL_StringBufCreate(40, HEAPID_GAME_EVENT);
    if (!font || !line) {
        if (font) GFL_FontFree(font);
        if (line) GFL_StringBufFree(line);
        close_board(board);
        return false;
    }
    service_labels(board, font, line);
    GFL_StringBufFree(line);
    GFL_FontFree(font);
    BmpWindow_FlushChar(board->window);
    highlight(board, 0);
    return true;
}

static GameEventReturnCode service_input(GameEvent *event, u32 *state, void *data)
{
    ServiceBoard *board = data;
    if (!*state) {
        GameData *game = GSYS_GetGameData(GameEvent_GetGameSystem(event));
        if (!open_board(board, *GetTrialHouseWorkPPtr(game))) return GAMEEVENT_DONE;
        *state = 1;
        return GAMEEVENT_CONTINUE;
    }
    unsigned keys = GCTX_HIDGetPressedKeys();
    if (keys & (PAD_BUTTON_A | PAD_BUTTON_B)) {
        run.choice = (keys & PAD_BUTTON_B) ? 7 : board->row + 1;
        GFL_SoundSEPlay(SEQ_SE_SELECT1);
        close_board(board);
        return GAMEEVENT_DONE;
    }
    if (keys & (PAD_KEY_UP | PAD_KEY_DOWN)) {
        highlight(board, (board->row + ((keys & PAD_KEY_UP) ? 5 : 1)) % 6);
        GFL_SoundSEPlay(SEQ_SE_SELECT1);
    }
    return GAMEEVENT_CONTINUE;
}

static bool service_page(GameSystem *gsys, unsigned page, bool *chained)
{
    GameEvent *parent = GSYS_GetNowEvent(gsys);
    if (!parent || !chained) return false;
    GameEvent *menu = GameEvent_Create(gsys, NULL, service_input, sizeof(ServiceBoard));
    if (!menu) return false;
    run.page = page;
    run.choice = 0;
    GameEvent_ChainNext(parent, menu);
    *chained = true;
    return true;
}

u16 unwritten_castle_action(GameSystem *gsys, u16 action, bool *chained)
{
    GameData *game = GSYS_GetGameData(gsys);
    if (action >= 0x300 && action <= 0x303) {
        UnwrittenCastleRecord r = unwritten_castle_record(action & 1);
        return action < 0x302 ? r.rooms * 7 : r.best;
    }
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work) return 0;
    if (action == 0x304 || action == 0x305) return start(work, action & 1, NULL);
    if (work->party != run.party) return 0;
    if (action == 0x30B) return run.earned;
    if (run.phase == IDLE) return 0;
    if (action == 0x306) return next_opponent(work);
    if (action == 0x308 && run.phase == RESULT) return end_round(game, work->stats[7] != 0);
    if (action == 0x309) return end_round(game, false);
    if (run.phase != PREP) return 0;
    if (action >= 0x37B && action <= 0x37F) return service_page(gsys, action - 0x37B, chained);
    if (action == 0x319) return run.choice;
    if (action == 0x307) {
        work->stats[7] = 0;
        run.phase = BATTLE;
        return OK;
    }
    if (action == 0x30A) return run.record.points;
    if (action == 0x30C) {
        if (run.record.rooms < 3 || darach() || !pay(50)) return 0;
        return end_round(game, true);
    }
    if (action == 0x30D) return darach();
    if (action == 0x30E) return run.record.rooms >= 3 && !darach();
    if (action == 0x30F) return run.round + 1;
    if (action >= 0x310 && action <= 0x315) return run.slot = (action - 0x310) % 3;
    if (action >= 0x316 && action <= 0x318)
        return get(PokemonParty_GetPkm(work->party, action - 0x316), PKM_PARAM_SPECIES);
    PartyPkm *p = PokemonParty_GetPkm(work->party, run.slot);
    if (action == 0x31C) return get(p, PKM_PARAM_HP);
    if (action == 0x31D) return get(p, PKM_PARAM_MAX_HP);
    if (action == 0x31E) return get(p, PKM_PARAM_ITEM);
    if (action == 0x31F) return run.level[run.slot];
    if (action >= 0x320 && action <= 0x322) return heal(p, action - 0x320);
    if (action >= 0x323 && action <= 0x325) {
        unsigned service = action - 0x323;
        unsigned price = upgrade_price(service);
        if (!price) return MAXED;
        if (!pay(price)) return POOR;
        run.record.upgrades += 1 << (service * 2);
        return OK;
    }
    if (action >= 0x326 && action <= 0x32A) {
        unsigned result = scout(action - 0x326);
        if (action != 0x327 || result != OK) return result;
        PokemonParty *foe = PokemonParty_Create(work->heapId);
        BattleInst_MakeParty(foe, &work->trainer.pokemon[run.slot], run.level[run.slot], 1, work->heapId);
        for (unsigned i = 0; i < 6; i++)
            run.stats[i] = get(PokemonParty_GetPkm(foe, 0), PKM_PARAM_MAX_HP + i);
        GFL_HeapFree(foe);
        return OK;
    }
    if (action >= 0x32B && action <= 0x330 && (run.known[run.slot] & 2))
        return run.stats[action - 0x32B];
    if (action >= 0x331 && action <= 0x334 && (run.known[run.slot] & 4))
        return work->trainer.pokemon[run.slot].moves[action - 0x331];
    if (action >= 0x335 && action <= 0x337) return rank(action - 0x335);
    if (action >= 0x338 && action <= 0x33A) return upgrade_price(action - 0x338);
    if (action >= 0x33B && action <= 0x33E) return get(p, PKM_PARAM_MOVE1_PP + action - 0x33B);
    if (action == 0x33F && (run.known[run.slot] & 1)) return work->trainer.pokemon[run.slot].species;
    if (action >= 0x340 && action <= 0x37A) return rent(p, action - 0x340);
    return 0;
}
