#ifndef BB2_POKEDEX_STRATEGY_H
#define BB2_POKEDEX_STRATEGY_H

#include <stdbool.h>
#include <stdint.h>
#include "types.h"
#include "gfl/heap/heap.h"
#include "gfl/graphics/graphics_cell_actor.h"
#include "struct_decls.h"

struct PokedexDetailParam;
struct PokedexDetailCommon;
struct PokedexDetailTouchbar;
struct PokedexDetailHeadbar;
struct PokedexDetailBlend;
struct PokedexInfo;

/* Top-level Pokédex open hook: drop Unova Dex & default to Habitat Dex */
void bb2_dex_on_open(PokemonDexSave *pokedex);

/* Promotion callback registered by Pokedex_Init so Habitat/Search jumps promote cleanly to National Dex */
typedef BOOL (*Bb2DexPromoteToNationalFn)(void *ctx, u16 target_sp, struct PokedexDetailCommon *common);
void bb2_dex_set_promote_cb(Bb2DexPromoteToNationalFn cb, void *ctx);

/* Detail page / tab coordination (5-tab bar: INFO | AREA | MOVES | CRY | FORMS) */
bool bb2_dex_is_moves_tab(void);
bool bb2_dex_is_active(void);
void bb2_dex_on_start_page(int *page);
bool bb2_dex_on_command(struct PokedexDetailCommon *common, int *command, int *nextPage);
void bb2_dex_register_touchbar(struct PokedexDetailTouchbar *touchbar);
bool bb2_dex_is_nav_locked(void);

/* Species & display-info overrides for interactive evolution jumping + START form cycling */
u16  bb2_dex_get_species_override(u16 list_species);
void bb2_dex_get_display_info(PokemonDexSave *pokedex, u16 species,
                              u32 *out_sex, u32 *out_rare, u32 *out_form, HeapID heap_id);

/* INFO / MOVES Strategy Guide panel lifecycle hooks */
void bb2_dex_info_init(HeapID heap_id,
                       struct PokedexInfo *info_main,
                       struct PokedexInfo *info_sub,
                       struct PokedexDetailBlend *blend_sub,
                       Font *font,
                       struct PokedexDetailCommon *common,
                       CellActor **lang_actors,
                       u32 lang_count);

void bb2_dex_info_on_mon_change(struct PokedexInfo *info_main,
                                struct PokedexDetailCommon *common,
                                CellActor **lang_actors,
                                u32 lang_count);

bool bb2_dex_info_touch(struct PokedexInfo *info_main,
                        struct PokedexDetailCommon *common);

void bb2_dex_info_keys(struct PokedexInfo *info_main,
                       struct PokedexDetailCommon *common,
                       CellActor **lang_actors,
                       u32 lang_count,
                       void (*on_mon_change)(void *ctx),
                       void *ctx);

void bb2_dex_info_start_out(struct PokedexDetailBlend *blend_main, bool closing);
void bb2_dex_info_sync_icons(const struct PokedexDetailBlend *blend_main);
void bb2_dex_info_end(struct PokedexDetailBlend *blend_sub);

#endif /* BB2_POKEDEX_STRATEGY_H */
