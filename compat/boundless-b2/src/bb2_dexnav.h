#ifndef BB2_DEXNAV_H
#define BB2_DEXNAV_H

#include <stdbool.h>
#include <stdint.h>

#include "types.h"
#include "struct_decls.h"
#include "field/encounter/encounter_pokemon_set.h"
#include "gfl/task/task_proc_system.h"

#ifdef __cplusplus
extern "C" {
#endif

#define BB2_DEXNAV_MAX_ZONE_SPECIES 24u
#define BB2_DEXNAV_SUBSCREEN_ID     13u

typedef struct {
    uint16_t species;
    uint8_t form;
    uint8_t mode;      /* 1 = Land, 2 = Water */
    uint8_t min_lv;
    uint8_t max_lv;
    uint8_t caught;    /* 1 if caught in Pokédex */
    uint8_t seen;      /* 1 if seen in Pokédex */
} Bb2DexNavZoneEntry;

/* Persistent save-buffer accessors (0x0A0C-byte B2DEXNAV buffer) */
uint16_t bb2_dexnav_get_search_level(uint16_t species);
uint16_t bb2_dexnav_get_chain_species(void);
uint16_t bb2_dexnav_get_chain_count(void);
void bb2_dexnav_reset_chain(void);
uint16_t bb2_dexnav_lookup_egg_move_file(uint16_t species);

/* Zone encounter table helpers */
uint32_t bb2_dexnav_collect_zone_species(GameData *game_data, Bb2DexNavZoneEntry *out, uint32_t max_entries);
bool bb2_dexnav_find_species_in_enc(const EncounterData *enc, uint16_t species, uint8_t form, uint8_t mode,
                                    uint8_t *out_min_lv, uint8_t *out_max_lv);

/* Overworld status & subscreen coordination (AL4 0x022139bc..0x02213cc0) */
bool bb2_dexnav_is_active_in_current_zone(GameSystem *gsys);
uint8_t bb2_dexnav_validate_zone(GameData *game_data);
void bb2_dexnav_ensure_subscreen(Field *field);
u32 bb2_dexnav_filter_subscreen_id(GameSystem *gsys, u32 requested_mode, u32 resolved_id);

/* Encounter rolling, spot spawning & phenomenon handling (AL4 0x02213d60..0x0221435c) */
void bb2_dexnav_roll_encounter(GameData *game_data);
void bb2_dexnav_start_search_spot(Field *field, EncounterSystem *enc_sys);
void bb2_dexnav_on_app_exit(void *unused);
void bb2_dexnav_update_phenomenon(EncounterSystem *enc_sys);
GameEvent *bb2_dexnav_check_phenomenon_event(EncounterSystem *enc_sys);

/* Overworld frame hook: battle-return chain check, zone check, R-button quick re-search (AL4 0x02214224) */
void bb2_dexnav_on_field_check(GameSystem *gsys, Field *field, u32 pressed_keys);

/* Wild battle injection hooks (AL4 0x0221446c, 0x0221438c, 0x02214424) */
void bb2_dexnav_on_gen_wilds(const EncounterManager *manager, WildPkmParam *params, int count);
void bb2_dexnav_on_create_wild_pkm(PartyPkm *pkm, WildPkmParam *param);
u32 bb2_dexnav_filter_wild_pid(u32 pid, WildPkmParam *param);

/* Full-screen DexNav app (DXNV replacement) & event launcher */
extern const GameProcFunctions kBb2DexNavProcFunctions;
GameEvent *bb2_dexnav_create_open_event(GameSystem *gsys, Field *field);

/* Overworld bottom-screen DexNav radar panel (DXNP replacement, FIELD_SUBSCREEN_ID_DEXNAV = 13) */
void *bb2_dexnav_subscreen_init(FieldSubscreen *subscreen, Field *field, HeapID heap_id);
void bb2_dexnav_subscreen_update(void *work, FieldSubscreen *subscreen, Field *field, BOOL active);
void bb2_dexnav_subscreen_terminate(void *work);

/* Helper implemented in effect_phenomenon.c (keeps EffectEncounterState private) */
extern void BB2_EffectEncounter_ForceDexNavUpdate(EncounterSystem *system, u8 active_mode);

#ifdef __cplusplus
}
#endif

#endif /* BB2_DEXNAV_H */
