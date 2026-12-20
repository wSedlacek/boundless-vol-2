#ifndef BB2_UI_H
#define BB2_UI_H

#include "types.h"
#include "struct_decls.h"
#include "gfl/heap/heap.h"
#include "nitro/fx.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Shared Number & Pokédex Display Helpers (ov087, ov162, ov186, ov207, ov255, ov296, ov298, ov299, ov302)
 * ============================================================================ */

void bb2_wordset_number_4digit(WordSet *ws, u32 bufId, s32 num, u32 digits, u32 padMode, BOOL halfWidth);
u16 bb2_dex_get_display_number(u16 internalSpecies);
void bb2_wordset_dex_number(WordSet *ws, u32 bufId, s32 num, u32 digits, u32 padMode, BOOL halfWidth);

/* Unified 162-slot Pokédex form-slot table */
s32 bb2_dex_form_slot(u16 species, u16 form);
u32 bb2_dex_category_msg_id(u16 species, u16 form, u32 stockMsgId);
u32 bb2_dex_entry_msg_id(u16 species, u16 form, u32 stockMsgId);
u32 bb2_dex_habitat_file_id(u16 species, u16 form);
u16 bb2_dex_nat_order_species(u32 natIndex1Based);

/* ============================================================================
 * Dynamic Move Type Resolution (ov207, ov258, ov287, ov288, ov322)
 * ============================================================================ */

u32 bb2_get_box_pkm_move_type(BoxPkm *pkm, u16 move);
u32 bb2_get_party_pkm_move_type(PartyPkm *pkm, u16 move);

/* ============================================================================
 * Badges, Box Clamps, Bag, Subway, Xtransceiver, Evolution & Battle Recorder
 * ============================================================================ */

u32 bb2_get_total_badge_count(TrainerGameInfoSave *card);
u32 bb2_box_get_available_clamped24(BoxSaveAccessor *box);
u32 bb2_box_unlock_clamped24(BoxSaveAccessor *box);

BOOL bb2_item_get_sell_price_override(u16 item, u32 *outPrice);
u32 bb2_item_get_tm_sort_key(u16 item);

u16 bb2_subway_get_partner_obj_code(u32 gender, u32 exState);
u32 bb2_xtransceiver_doctor_evo_msg(PartyPkm *pkm, u16 species, u32 *outMsgId);
u16 bb2_evo_learn_next_move(PartyPkm *pkm, u32 *learnIndex, HeapID heapId);
BOOL bb2_evo_is_non_cancellable_method(u8 method);
BOOL bb2_multicell_get_party_pkm_offset(PartyPkm *pkm, u32 dir, fx32 x, fx32 z, s8 *outDx, s8 *outDy);

void bb2_battle_rec_load_pkm_ext(void *src, PartyPkm *dst);

/* ============================================================================
 * Party Menu Custom Items, Forme Changes & Extended Fusion (ov165)
 * ============================================================================ */

typedef struct {
    u8 occupied;
    u8 subFormIdx;
    u8 pad[2];
    u8 boxPkmBytes[136];
} Bb2ExtFusionSlot;

typedef struct {
    u16 item;
    u16 species;
    u32 cosplayMaskFlag;
    u8 formA;
    u8 formB;
    u16 moveA;
    u16 moveB;
} Bb2FormeItemEntry;

typedef struct {
    u16 item;
    u16 swapItem;
    u16 partner0;
    u16 partner1;
    u16 isSep;
    u16 hostSpecies;
    u16 saveSlot;
} Bb2ExtFusionEntry;

BOOL bb2_party_is_custom_item(u16 item);
BOOL bb2_party_custom_item_can_use(PartyPkm *pkm, u16 item);
BOOL bb2_party_custom_item_use(PartyPkm *pkm, u16 item);
u32 bb2_party_ability_item_resolve(PartyPkm *pkm, u32 mode, u32 *outNewPid, u32 *outNewHidden);
s32 bb2_party_mint_find_index(u16 item);
BOOL bb2_party_is_level_capped_for_candy(PartyPkm *pkm);
BOOL bb2_party_is_infinite_candy(u16 item, HeapID heapId);

BOOL bb2_party_find_forme_item(u16 item, Bb2FormeItemEntry *out);
u16 bb2_party_forme_item_get_move_a(u32 idx);
u16 bb2_party_forme_item_get_move_b(u32 idx);
u16 bb2_party_forme_item_get_species(u32 idx);

BOOL bb2_party_find_ext_fusion_item(u16 item, Bb2ExtFusionEntry *out);
Bb2ExtFusionSlot *bb2_party_get_ext_fusion_slot(u16 saveSlot);
void bb2_party_set_active_ext_fusion_slot(Bb2ExtFusionSlot *slot);
Bb2ExtFusionSlot *bb2_party_get_active_ext_fusion_slot(void);
void bb2_party_swap_bag_key_item(BagSave *bag, u16 oldItem, u16 newItem);

/* ============================================================================
 * PWT Extended Tournaments 16..21 & Win Record (ov055, ov134, ov135, ov326)
 * ============================================================================ */

#define BB2_PWT_6V6_SINGLE_MASK 0x003F07E6u

u16 bb2_pwt_get_extra_win_work_id(u32 extraIdx);
u8 bb2_pwt_get_extra_open_remap(u32 extraIdx);
u8 bb2_pwt_get_extra_rank(u32 extraIdx);
u8 bb2_pwt_get_extra_winrec_gate(u32 extraIdx);
u16 bb2_pwt_get_ext_defeat_flag(u32 extIdx);
u8 bb2_pwt_get_ext_trainer_class_hi(u32 extIdx);
u16 bb2_pwt_get_trainer_line_base(u32 trainer, u32 version);
BOOL bb2_pwt_is_ext_trainer_eligible(u32 extraIdx, u32 trainerIdx, u32 playerGender);

/* ============================================================================
 * Dynamic Demo3D Scene 0 Loader (ov012 & ov293)
 * ============================================================================ */

void bb2_demo3d_load_scene0(u8 param);
BOOL bb2_demo3d_get_scene0(const void **outSetup, const void **outCmds,
                           const void **outEndCmds, const void **outUnits,
                           u32 *outUnitCount);

#ifdef __cplusplus
}
#endif

#endif /* BB2_UI_H */
