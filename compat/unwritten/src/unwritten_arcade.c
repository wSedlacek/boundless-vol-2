#include "unwritten_arcade.h"
#include "unwritten_bw1_offsets.h"
#include "battle/battle_event.h"
#include "battle/battle_field.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/facility/facility_tool.h"
#include "battle/server/server_flow.h"
#include "constants/battle.h"
#include "constants/moves.h"
#include "constants/pokemon.h"
#include "constants/types.h"
#include "field/event/event_trial_house_work.h"
#include "unwritten_frontier_ui.h"
#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"

/* Arcade game board: black left curtain (col 35, clear of player icons) and
 * crimson right curtain (col 220, clear of foe icons) fill the wide wings. */
static const short kArcadeWideMain[][8] = {
    WIDE_FILL(WIDE_BG(1), 0, 192, -32, 0, 35),
    WIDE_FILL(WIDE_BG(1), 0, 192, 256, 288, 220),
    WIDE_MOVE(WIDE_BG(1), 0, 192, 0, 256, 0),
};
#endif
#include "nitro/hw.h"
#include "gfl/gfl_graphics.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "field/player/player_state.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_battle_subway.h"
#include "tournament/battle_subway/battle_subway_script.h"
#include <string.h>
#include <stdlib.h>

typedef struct {
    u16 berries[8], expertBerries[10], items[11], expertItems[11], advancedItems[13], advancedBerries[20];
    u8 bp[9], padding;
} ArcadeTables;

_Static_assert(sizeof(ArcadeTables) == 156, "Reforged Arcade tables");

enum {
    DAMAGE, POISON, PARALYZE, BURN, SLEEP, FREEZE, BERRY, ITEM, LEVEL,
    OTHER = 9, SUN = 18, RAIN, SAND, HAIL, TRICK_ROOM, FASTER, SLOWER,
    RANDOM_CURSOR, TEAM_SWAP, BONUS, PASS, BLANK, FOG, PANEL_COUNT
};

static struct {
    ArcadeTables data;
    UnwrittenArcadeRecord record;
    u16 trainers[7];
    unsigned mode, round, panel;
    bool spinning, battling;
    BattleSetup *fieldSetup;
} run;

enum { BOARD_PALETTE = 1, PANEL_PALETTE = 2, CURSOR_PALETTE = 3, PARTY_PALETTE = 4 };

typedef struct {
    u16 palette[16];
    u8 tiles[32][25 * 32];
} PanelSet;

typedef struct {
    BmpWindow *window;
    PanelSet *panels;
    int planes;
    u16 previous[9][16];
    u8 tiles[16];
    unsigned frame, cursor, interval;
} Board;

static void panel(Board *board, unsigned index, unsigned state)
{
    unsigned x = 6 + index % 4 * 5, y = 2 + index / 4 * 5;
    GFLBitmap src = { board->panels[state].tiles[board->tiles[index]], 40, 40, 32, GFL_BITMAP_WRAPPED };
    GFL_BitmapCopyArea(&src, BmpWindow_GetBitmap(board->window), 0, 0, x * 8, y * 8, 40, 40, GFL_BITMAP_NO_COLOR_KEY);
    GFL_BGSystemSetScriptPaletteNumber(1, x, y, 5, 5, state ? CURSOR_PALETTE : PANEL_PALETTE);
}

static void show_teams(Board *board, TrialHouseWork *work, const u16 *backdrop)
{
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *mon = PokemonParty_GetPkm(work->party, i);
        unwritten_frontier_icon(board->window, 0, 4 + i * 5, PARTY_PALETTE + i,
                           PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL),
                           PokemonParty_GetParam(mon, PKM_PARAM_FORM, NULL), backdrop);
        BSubwayPokemon *foe = &work->trainer.pokemon[i];
        unwritten_frontier_icon(board->window, 28, 4 + i * 5, PARTY_PALETTE + 3 + i,
                           foe->species, foe->form, backdrop);
    }
}

static bool start_board(Board *board, TrialHouseWork *work)
{
    if (!work || GFL_ArcSystemGetDataLength(211, 3090) != 3 * sizeof(PanelSet) ||
        GFL_ArcSystemGetDataLength(211, 3091) != 32 + 768 * 32) return false;
    board->window = BmpWindow_CreateDynamic(1, 0, 0, 32, 24, BOARD_PALETTE, TRUE);
    if (!board->window) return false;
    // The 76,896-byte sheet exceeds the entire DS game-event heap.
    board->panels = malloc(3 * sizeof(PanelSet));
    if (!board->panels) {
        BmpWindow_Free(board->window);
        return false;
    }
    GFL_ArcSystemRead(board->panels, 211, 3090);
    u16 backdrop[16];
    board->planes = unwritten_frontier_hide_field();
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kArcadeWideMain);
#endif
    memcpy(board->previous, (const void *)(HW_BG_PLTT + BOARD_PALETTE * 32), sizeof(board->previous));
    GFL_ArcSystemReadRange(backdrop, 211, 3091, 0, 32);
    GFL_ArcSystemReadRange(BmpWindow_GetBitmap(board->window)->pixels, 211, 3091, 32, 768 * 32);
    GFL_BGSystemUploadStdPalette(1, backdrop, 32, BOARD_PALETTE * 32);
    GFL_BGSystemUploadStdPalette(1, board->panels[0].palette, 32, PANEL_PALETTE * 32);
    GFL_BGSystemUploadStdPalette(1, board->panels[1].palette, 32, CURSOR_PALETTE * 32);
    BmpWindow_FlushMap(board->window);
    show_teams(board, work, backdrop);
    board->interval = 16 - (run.record.board & 7) * 2;
    board->frame = 0;
    board->cursor = GFL_RandomLCAlt(16);
    for (unsigned i = 0; i < 16; i++) {
        unsigned id = GFL_RandomLCAlt(PANEL_COUNT);
        if (id == PASS && run.trainers[run.round] >= 311) id = BLANK;
        board->tiles[i] = id;
        panel(board, i, i == board->cursor);
    }
    BmpWindow_FlushChar(board->window);
    GFL_BGSystemLoadScript(1);
    return true;
}

static GameEventReturnCode spin(GameEvent *event, u32 *state, void *data)
{
    Board *board = data;
    if (*state == 0) {
        GameData *game = GSYS_GetGameData(GameEvent_GetGameSystem(event));
        if (!start_board(board, *GetTrialHouseWorkPPtr(game))) {
            run.spinning = false;
            run.panel = PANEL_COUNT;
            return GAMEEVENT_DONE;
        }
        *state = 1;
    } else if (*state == 1) {
        board->frame++;
        if (board->frame >= 8 && (GCTX_HIDGetPressedKeys() & PAD_BUTTON_A)) {
            run.panel = board->tiles[board->cursor];
            run.record.board &= 7;
            GFL_BGSystemUploadStdPalette(1, board->panels[2].palette, 32, CURSOR_PALETTE * 32);
            panel(board, board->cursor, 2);
            BmpWindow_FlushChar(board->window);
            board->frame = 0;
            *state = 2;
        } else if (board->frame % board->interval == 0) {
            panel(board, board->cursor, 0);
            unsigned step = run.record.board & 8 ? 1 + GFL_RandomLCAlt(15) : 1;
            board->cursor = (board->cursor + step) % 16;
            panel(board, board->cursor, 1);
            BmpWindow_FlushChar(board->window);
            GFL_BGSystemLoadScript(1);
        }
    } else if (++board->frame >= 24) {
        BmpWindow_ClearScreenNow(board->window);
        unwritten_frontier_restore_field(board->planes);
        GFL_BGSystemUploadStdPalette(1, board->previous, sizeof(board->previous), BOARD_PALETTE * 32);
        BmpWindow_Free(board->window);
        free(board->panels);
        run.spinning = false;
        return GAMEEVENT_DONE;
    }
    return GAMEEVENT_CONTINUE;
}

static bool immune(PartyPkm *mon, unsigned effect)
{
    unsigned first = PokemonParty_GetParam(mon, PKM_PARAM_TYPE1, NULL);
    unsigned second = PokemonParty_GetParam(mon, PKM_PARAM_TYPE2, NULL);
    unsigned ability = PokemonParty_GetParam(mon, PKM_PARAM_ABILITY, NULL);
    switch (effect) {
    case POISON: return first == TYPE_POISON || second == TYPE_POISON ||
                        first == TYPE_STEEL || second == TYPE_STEEL || ability == 17;
    case PARALYZE: return first == TYPE_GROUND || second == TYPE_GROUND || ability == 7;
    case BURN: return first == TYPE_FIRE || second == TYPE_FIRE || ability == 41;
    case SLEEP: return ability == 15 || ability == 72;
    case FREEZE: return first == TYPE_ICE || second == TYPE_ICE || ability == 40;
    default: return false;
    }
}

static u16 prize(bool berry)
{
    ArcadeTables *data = &run.data;
    if (run.record.rooms < 3)
        return berry ? data->berries[GFL_RandomLCAlt(8)] : data->items[GFL_RandomLCAlt(11)];
    if (run.record.rooms < 6)
        return berry ? data->advancedBerries[GFL_RandomLCAlt(20)] : data->advancedItems[GFL_RandomLCAlt(13)];
    return berry ? data->expertBerries[GFL_RandomLCAlt(10)] : data->expertItems[GFL_RandomLCAlt(11)];
}

static void affect(PokemonParty *party, unsigned effect)
{
    static const u8 status[OTHER] = {0, CONDITION_POISON, CONDITION_PARALYSIS, CONDITION_BURN,
                                CONDITION_SLEEP, CONDITION_FREEZE};
    bool single = effect == SLEEP || effect == FREEZE;
    unsigned start = single ? GFL_RandomLCAlt(3) : 0;
    u16 item = (effect == ITEM || effect == BERRY) ? prize(effect == BERRY) : 0;
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *mon = PokemonParty_GetPkm(party, (start + i) % 3);
        if (effect == DAMAGE) {
            unsigned hp = PokemonParty_GetParam(mon, PKM_PARAM_MAX_HP, NULL);
            PokemonParty_SetParam(mon, PKM_PARAM_HP, hp - hp / 5);
        } else if (effect == LEVEL) {
            setLevel(mon, 53);
            PokemonParty_Recover(mon);
        } else if (effect == ITEM || effect == BERRY) {
            PokemonParty_SetParam(mon, PKM_PARAM_ITEM, item);
        } else if (effect <= FREEZE && !immune(mon, effect)) {
            PokemonParty_SetParam(mon, PKM_PARAM_STATUS, status[effect]);
            if (single) break;
        }
    }
}

void unwritten_arcade_setup(GameData *game, PokemonParty *party, BattleSetup *setup)
{
    if (!run.battling || PlayerState_GetZoneID(GameData_GetPlayerState(game)) != UNWRITTEN_SINNOH_ZONE_BASE + 565)
        return;
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work || work->party != party) return;
    unsigned panel = run.panel;
    if (panel < SUN) {
        affect(setup->party[panel / OTHER], panel % OTHER);
    } else if (panel <= HAIL) {
        static const u8 weather[] = {BTL_WEATHER_SUN, BTL_WEATHER_RAIN, BTL_WEATHER_SANDSTORM, BTL_WEATHER_HAIL};
        setup->fieldSituation.env.weather = weather[panel - SUN];
    } else if (panel == TRICK_ROOM || panel == FOG) {
        run.fieldSetup = setup;
    } else if (panel == TEAM_SWAP) {
        PokemonParty *player = setup->party[0];
        setup->party[0] = setup->party[1];
        setup->party[1] = player;
    }
}

// Gen 5 has no dense fog weather. Bind its accuracy modifier to this battle's event list.
static void fog_accuracy(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work)
{
    (void)item;
    (void)flow;
    (void)monId;
    (void)work;
    BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x999);
}

static void clear_fog(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work)
{
    (void)flow;
    (void)monId;
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE) == MOVE_DEFOG) BattleEventItem_Remove(item);
}

void unwritten_arcade_field(BattleServerFlow *flow)
{
    static const BattleEventHandlerEntry fog[] = {
        {BATTLE_EVENT_GET_MOVE_ACCURACY, fog_accuracy},
        {BATTLE_EVENT_MOVE_EXECUTE_EFFECTIVE, clear_fog},
    };
    if (!run.fieldSetup || !run.battling || run.fieldSetup != GetBattleSetup(flow->mainModule)) return;
    run.fieldSetup = NULL;
    if (run.panel == TRICK_ROOM) {
        FieldStatusAddEffect(FIELD_CONDITION_TRICK_ROOM, MakeConditionPermanent());
    } else if (run.panel == FOG) {
        BattleEvent_AddItem(BATTLE_EVENT_FACTOR_FIELD, FIELD_CONDITION_WEATHER, 3, 0, 0, fog, 2);
    }
}

static bool init_run(unsigned mode, const UnwrittenFrontierRest *rest)
{
    u16 ranges[16][2];
    if (GFL_ArcSystemGetDataLength(211, 2608) != sizeof(ranges) ||
        GFL_ArcSystemGetDataLength(211, 3089) != sizeof(run.data)) return false;
    GFL_ArcSystemRead(ranges, 211, 2608);
    GFL_ArcSystemRead(&run.data, 211, 3089);
    run.mode = mode;
    run.record = unwritten_arcade_record(mode);
    run.round = rest ? rest->round : 0;
    run.battling = run.spinning = false;
    run.fieldSetup = NULL;
    if (rest && (run.record.board > 15 || memcmp(rest->payload, &run.record, sizeof(run.record)))) return false;
    unsigned tier = run.record.rooms < 7 ? run.record.rooms : 7;
    for (unsigned i = 0; i < 7; i++) {
        if (!mode && i == 6 && (tier == 2 || tier == 6)) {
            run.trainers[i] = tier == 2 ? 311 : 312;
            if (rest && rest->trainers[i] != run.trainers[i]) return false;
            continue;
        }
        const u16 *range = ranges[tier + (i == 6 ? 8 : 0)];
        if (range[1] >= 300 || range[1] < range[0] + 6) return false;
        unsigned id = rest ? rest->trainers[i] : range[0] + GFL_RandomLCAlt(range[1] - range[0] + 1);
        if (id < range[0] || id > range[1]) return false;
        for (unsigned j = 0; j < i;) {
            if (run.trainers[j++] != id) continue;
            if (rest) return false;
            id = id == range[1] ? range[0] : id + 1;
            j = 0;
        }
        run.trainers[i] = id;
    }
    return true;
}

bool unwritten_arcade_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest)
{
    if (run.spinning || run.battling || run.round < 1 || run.round >= 7 ||
        PokemonParty_GetPkmCount(work->party) != 3) return false;
    rest->mode = run.mode;
    rest->round = run.round;
    memcpy(rest->trainers, run.trainers, sizeof(run.trainers));
    memcpy(rest->payload, &run.record, sizeof(run.record));
    return true;
}

bool unwritten_arcade_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest)
{
    if (rest->mode > 1 || rest->round < 1 || rest->round >= 7 ||
        PokemonParty_GetPkmCount(work->party) != 3 || !init_run(rest->mode, rest)) return false;
    work->capacity = 3;
    for (unsigned i = 0; i < 3; i++) {
        PartyPkm *mon = PokemonParty_GetPkm(work->party, i);
        unsigned species = PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
        if (!species || PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return false;
        for (unsigned j = 0; j < i; j++) {
            if (PokemonParty_GetParam(PokemonParty_GetPkm(work->party, j), PKM_PARAM_SPECIES, NULL) == species)
                return false;
        }
        PokemonParty_SetParam(mon, PKM_PARAM_ITEM, 0);
    }
    return true;
}

static bool start(TrialHouseWork *work, unsigned mode)
{
    if (!init_run(mode, NULL)) return false;
    TrialHouse_SetBattleMode(work, mode);
    work->capacity = 3;
    PokemonParty_InitCore(work->party, 3);
    return true;
}

static unsigned select_member(GameData *game, TrialHouseWork *work, unsigned slot)
{
    PokemonParty *party = GameData_GetParty(game);
    int count = PokemonParty_GetPkmCount(work->party);
    if (count >= 3 || slot >= (unsigned)PokemonParty_GetPkmCount(party)) return 0;
    PartyPkm *mon = PokemonParty_GetPkm(party, slot);
    unsigned species = PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
    if (!species || PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return 0;
    for (int i = 0; i < count; i++) {
        if (PokemonParty_GetParam(PokemonParty_GetPkm(work->party, i), PKM_PARAM_SPECIES, NULL) == species)
            return 0;
    }
    if (!PokemonParty_AddPkm(work->party, mon)) return 0;
    PartyPkm *copy = PokemonParty_GetPkm(work->party, count);
    PokemonParty_SetParam(copy, PKM_PARAM_ITEM, 0);
    return count + 1;
}

static unsigned prepare(GameSystem *gsys, TrialHouseWork *work, bool *chained)
{
    GameEvent *event = GSYS_GetNowEvent(gsys);
    if (!event || !chained || run.round >= 7 || run.battling || run.spinning ||
        PokemonParty_GetPkmCount(work->party) != 3) return 0;
    unsigned id = run.trainers[run.round];
    u16 *pool = BattleInst_MakeRomTrainer(&work->trainer, 212, 329 + id, 15, work->heapId);
    BattleInst_MakeRomTeam(pool, id, work->trainer.pokemon, 3, 211, NULL, NULL, NULL, NULL,
                           BattleSubwayScript_GetMonIv(id), work->heapId);
    GFL_HeapFree(pool);
    for (unsigned i = 0; i < 3; i++) work->trainer.pokemon[i].item = 0;
    PokemonParty_RecoverAll(work->party);
    work->stats[7] = 0;
    GameEvent *board = GameEvent_Create(gsys, NULL, spin, sizeof(Board));
    if (!board) return 0;
    run.spinning = true;
    GameEvent_ChainNext(event, board);
    *chained = true;
    return 1;
}

static unsigned result(GameData *game, TrialHouseWork *work, bool retire)
{
    if (!retire && !run.battling) return 0;
    run.fieldSetup = NULL;
    run.battling = false;
    if (retire || (!work->stats[7] && run.panel != PASS)) {
        run.record.rooms = run.record.board = 0;
        unwritten_arcade_store(run.mode, run.record);
        return 0;
    }
    unsigned wins = run.record.rooms * 7 + ++run.round;
    if (wins > run.record.best) run.record.best = wins > 9999 ? 9999 : wins;
    bool boss = run.trainers[run.round - 1] >= 311;
    unsigned bp = 0;
    if (run.round == 7) {
        if (run.record.rooms < 9999 / 7) run.record.rooms++;
        if (boss) run.record.prints |= wins == 21 ? 1 : 2;
        bp = boss ? 20 : run.data.bp[run.record.rooms < 8 ? run.record.rooms : 8];
        BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), bp);
    }
    unwritten_arcade_store(run.mode, run.record);
    return boss ? wins : bp ? bp : 1;
}

u16 unwritten_arcade_action(GameSystem *gsys, u16 action, bool *chained)
{
    GameData *game = GSYS_GetGameData(gsys);
    if (action == 0x380 || action == 0x381) return unwritten_arcade_record(action - 0x380).rooms * 7;
    if (action == 0x382 || action == 0x383) return unwritten_arcade_record(action - 0x382).best;
    if (action == 0x384) return unwritten_arcade_record(0).prints;
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work) return 0;
    if (action == 0x385 || action == 0x386) return start(work, action - 0x385);
    if (action >= 0x387 && action <= 0x38C) return select_member(game, work, action - 0x387);
    if (action == 0x38D) return run.round + 1;
    if (action == 0x38E) return prepare(gsys, work, chained);
    if (action == 0x38F && !run.spinning && !run.battling && run.round < 7) {
        if (run.panel >= PANEL_COUNT) return PANEL_COUNT;
        if (run.panel == FASTER && run.record.board < 7) run.record.board++;
        if (run.panel == SLOWER && run.record.board) run.record.board--;
        if (run.panel == RANDOM_CURSOR) run.record.board |= 8;
        if (run.panel == BONUS) BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), 1);
        run.battling = true;
        return run.panel;
    }
    if (action == 0x390 || action == 0x391) return result(game, work, action == 0x391);
    if (action == 0x392 && run.round < 7) return run.trainers[run.round] >= 311;
    return 0;
}
