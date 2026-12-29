#include "unwritten_grotto.h"

#include "bb2_ext_save.h"
#include "constants/arc.h"
#include "field/player/player_state.h"
#include "field/encounter/encounter.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "system/game/game_data.h"
#include "system/game/game_event_work.h"
#include "system/save_data/save_data_pokedex.h"
#include "unwritten_bw1_offsets.h"

enum { GROTTO_COUNT = 21, VERITY = 20, ORIGIN = 0x51F9, STARTER = 0x51DB };

typedef struct {
    u16 species[4];
    u8 minimum, limit, female[4];
} GrottoSlot;

typedef struct {
    GrottoSlot pokemon[3];
    u8 stones, starters;
    u16 items[8][4];
} GrottoFile;

_Static_assert(sizeof(GrottoFile) == 108, "Sinnoh grotto record size");

// One byte per clearing in unused RGNV flags 45A0..45FF and works 51FA..51FE.
// The low nibble is the slot plus one, the high nibble fixes its variation.
static u8 *contents(unsigned index)
{
    if (index < 12) return bb2_event_work_get_flag_byte(0x45A0 + index * 8);
    index -= 12;
    return (u8 *)bb2_event_work_get_work_ptr(0x51FA + index / 2) + index % 2;
}

static int current(GameData *game)
{
    if (PlayerState_GetZoneID(GameData_GetPlayerState(game)) != UNWRITTEN_SINNOH_ZONE_BASE + 335) return -1;
    unsigned door = *EventWork_GetWorkPtr(GameData_GetEventWork(game), ORIGIN);
    return door && door <= GROTTO_COUNT * 2 ? (int)((door - 1) / 2) : GROTTO_COUNT;
}

static u16 otherStarter(GameData *game, unsigned slot)
{
    const u16 starters[] = {977, 910, 393};
    u16 chosen = *EventWork_GetWorkPtr(GameData_GetEventWork(game), STARTER);
    for (unsigned i = 0; i < 3; ++i) {
        if (starters[i] == chosen) continue;
        if (!slot) return starters[i];
        --slot;
    }
    return 0;
}

static unsigned starterChance(GameData *game, unsigned slot)
{
    PokemonDexSave *dex = GameData_GetPokedex(game);
    u16 first = otherStarter(game, slot);
    for (u16 i = first; i < first + 3; ++i) {
        if (PokemonDex_IsCaught(dex, i)) return 1;
    }
    return 15;
}

void unwritten_grotto_refill(GameData *game)
{
    unsigned zone = PlayerState_GetZoneID(GameData_GetPlayerState(game));
    if (zone - UNWRITTEN_SINNOH_ZONE_BASE >= UNWRITTEN_SINNOH_ZONE_COUNT) return;
    int inside = current(game);
    for (int i = 0; i < GROTTO_COUNT; ++i) {
        u8 *value = contents(i);
        if (i == inside || *value || GFL_RandomLC(100) >= 5) continue;
        unsigned a = i == VERITY ? starterChance(game, 0) : 1;
        unsigned b = i == VERITY ? starterChance(game, 1) : 4;
        unsigned c = i == VERITY ? 4 : 15;
        unsigned roll = GFL_RandomLC(100);
        unsigned slot;
        if (roll < a + b + c) {
            slot = roll < a ? 1 : roll < a + b ? 2 : 3;
        } else {
            unsigned item = GFL_RandomLC(40);
            slot = 4 + GFL_RandomLC(2) * 4 + (item < 1 ? 0 : item < 5 ? 1 : item < 15 ? 2 : 3);
        }
        *value = (u8)(slot <= 3 ? slot : slot | (GFL_RandomLC(4) << 4));
    }
}

BOOL unwritten_grotto_prepare(GameData *game, u16 *species, u16 *female, u16 *visibleItem)
{
    int index = current(game);
    if (index < 0) return FALSE;
    EventWork *work = GameData_GetEventWork(game);
    u8 value = index < GROTTO_COUNT ? *contents(index) : 0;
    unsigned slot = value & 15, variant = value >> 4;
    *species = *female = *visibleItem = 0;
    for (unsigned id = 0x4001; id <= 0x4005; ++id) *EventWork_GetWorkPtr(work, id) = 0;
    if (!slot || slot > 11) return TRUE;
    GrottoFile file;
    GFL_ArcSystemReadRange(&file, ARCID_SCRCMD_HIDDEN_HOLLOW, 20 + index, 0, sizeof(file));
    if (slot <= 3) {
        GrottoSlot *mon = &file.pokemon[slot - 1];
        *species = file.starters && slot < 3 ? otherStarter(game, slot - 1) : mon->species[0];
        unsigned levels = mon->limit - mon->minimum;
        if (!variant || variant > 2 * levels) {
            variant = 1 + 2 * GFL_RandomLC(levels) + (GFL_RandomLC(100) < mon->female[0]);
            *contents(index) = (u8)(slot | (variant << 4));
        }
        *female = (variant - 1) & 1;
        *EventWork_GetWorkPtr(work, 0x4001) = *species;
        *EventWork_GetWorkPtr(work, 0x4002) = mon->minimum + (variant - 1) / 2;
        *EventWork_GetWorkPtr(work, 0x4003) = STATIC_ENCOUNTER_FLAG_NOT_SHINY |
            STATIC_ENCOUNTER_FLAG_HIDDEN_ABILITY |
            (*female ? STATIC_ENCOUNTER_FLAG_FEMALE : STATIC_ENCOUNTER_FLAG_MALE);
    } else {
        *EventWork_GetWorkPtr(work, 0x4004) = file.items[slot - 4][variant % 4];
        *visibleItem = slot < 8;
        *EventWork_GetWorkPtr(work, 0x4005) = *visibleItem;
    }
    return TRUE;
}

BOOL unwritten_grotto_clear(GameData *game)
{
    int index = current(game);
    if (index < 0) return FALSE;
    if (index < GROTTO_COUNT) *contents(index) = 0;
    *EventWork_GetWorkPtr(GameData_GetEventWork(game), 0x4004) = 0;
    return TRUE;
}
