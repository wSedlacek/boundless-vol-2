#include "bb2_ui.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"
#include "bb2_overworld.h"
#include "bb2_pml.h"

#include "app/battle_recorder/battle_recorder_tool.h"
#include "constants/arc.h"
#include "constants/pokemon.h"
#include "constants/species.h"
#include "constants/types.h"
#include "demo/demo_3d/demo_3d_data.h"
#include "field/map/map.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/heap/heap.h"
#include "nitro/mi.h"
#include "pml/pml_item.h"
#include "pml/pml_move_tool.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/game/game_data.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_save_control.h"
#include "system/ui/ui_word_set.h"

extern void *PML_PkmGetParamBlockCore(BoxPkm *pkm, u32 pid, u32 block);

/* ============================================================================
 * 1. Number Formatting & Pokédex Display Helpers
 * ============================================================================ */

void bb2_wordset_number_4digit(WordSet *ws, u32 bufId, s32 num, u32 digits, u32 padMode, BOOL halfWidth) {
    if ((u32)num > 999u && digits < 4u) {
        digits = 4u;
    }
    WordSetNumber(ws, bufId, num, digits, padMode, halfWidth);
}

u16 bb2_dex_get_display_number(u16 internalSpecies) {
    if (bb2_dex_is_ext_species(internalSpecies)) {
        return (u16)(bb2_al4_u16(0x02206922u + (u32)(internalSpecies - 710u) * 2u) & 0x3FFFu);
    }
    return internalSpecies;
}

void bb2_wordset_dex_number(WordSet *ws, u32 bufId, s32 num, u32 digits, u32 padMode, BOOL halfWidth) {
    if (num >= 710 && num <= 1085) {
        num = (s32)bb2_dex_get_display_number((u16)num);
    }
    bb2_wordset_number_4digit(ws, bufId, num, digits, padMode, halfWidth);
}

typedef struct {
    u16 species;
    u8 formStart;
    u8 formCount;
    u8 slotBase;
} Bb2DexFormRun;

static const Bb2DexFormRun sBb2DexFormRuns[84] = {
    /* Slots 0..70: stock species (< 710) */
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
    /* Slots 71..161: extended species (710..1085) */
    { 712, 2,  1,  71 }, { 716, 1,  4,  72 }, { 717, 1,  5,  76 }, { 718, 1,  4,  81 },
    { 723, 1,  1,  85 }, { 724, 1,  2,  86 }, { 761, 1,  1,  88 }, { 830, 1,  1,  89 },
    { 868, 1,  1,  90 }, { 875, 1,  1,  91 }, { 876, 1,  1,  92 }, { 877, 1,  1,  93 },
    { 885, 1, 19,  94 }, { 928, 1,  7, 113 }, { 929, 1,  3, 120 }, { 930, 1,  3, 123 },
    { 941, 1,  2, 126 }, { 951, 1,  1, 128 }, { 958, 1,  1, 129 }, { 962, 1,  1, 130 },
    { 970, 1, 17, 131 }, { 975, 1,  1, 148 }, {1008, 1,  3, 149 }, {1011, 1,  1, 152 },
    {1030, 1,  1, 153 }, {1048, 1,  2, 154 }, {1051, 1,  3, 156 }, {1054, 1,  2, 159 },
    {1065, 1,  1, 161 },
};

s32 bb2_dex_form_slot(u16 species, u16 form) {
    for (u32 i = 0; i < 84u; i++) {
        if (sBb2DexFormRuns[i].species == species) {
            if (form >= sBb2DexFormRuns[i].formStart &&
                form < (u16)(sBb2DexFormRuns[i].formStart + sBb2DexFormRuns[i].formCount)) {
                return (s32)sBb2DexFormRuns[i].slotBase + (s32)(form - sBb2DexFormRuns[i].formStart);
            }
            return -1;
        }
    }
    return -1;
}

u32 bb2_dex_category_msg_id(u16 species, u16 form, u32 stockMsgId) {
    if (stockMsgId == 0u) {
        return 0u;
    }
    s32 slot = bb2_dex_form_slot(species, form);
    if (slot >= 0) {
        return (u32)(1026 + slot);
    }
    if (bb2_dex_is_ext_species(species)) {
        return (stockMsgId >= 60u) ? (stockMsgId - 60u) : stockMsgId;
    }
    return stockMsgId;
}

u32 bb2_dex_entry_msg_id(u16 species, u16 form, u32 stockMsgId) {
    if (stockMsgId == 0u) {
        return 0u;
    }
    s32 slot = bb2_dex_form_slot(species, form);
    if (slot >= 0) {
        return (u32)(1109 + slot);
    }
    if (bb2_dex_is_ext_species(species)) {
        return (u32)species + 23u;
    }
    return stockMsgId;
}

u32 bb2_dex_habitat_file_id(u16 species, u16 form) {
    s32 slot = bb2_dex_form_slot(species, form);
    if (slot >= 0) {
        return (u32)(1086 + slot);
    }
    return (u32)species;
}

u16 bb2_dex_nat_order_species(u32 natIndex1Based) {
    if (natIndex1Based >= 650u && natIndex1Based <= 1025u) {
        return bb2_al4_u16(0x02201038u + (natIndex1Based - 650u) * 2u);
    }
    return (u16)natIndex1Based;
}

/* ============================================================================
 * 2. Dynamic Move Type Resolution
 * ============================================================================ */

static BOOL is_dynamic_type_move(u16 move) {
    return (move == 449u || move == 686u || move == 718u || move == 783u || move == 904u);
}

static u32 resolve_dynamic_move_type(u16 move, u16 species, u16 form, u16 item) {
    if (move == 718u /* Multi-Attack */) {
        for (u32 a = 0x02211DDAu; ; a += 4u) {
            u16 k = bb2_al4_u16(a);
            if (k == 0u) {
                return TYPE_NORMAL;
            }
            if (k == item) {
                return bb2_al4_u16(a + 2u);
            }
        }
    }
    if (move == 449u /* Judgment */) {
        return bb2_item_get_arceus_plate_type(item);
    }
    if (move == 783u /* Aura Wheel */) {
        return (species == 890u /* Morpeko */ && form == 1u) ? TYPE_DARK : TYPE_ELECTRIC;
    }
    if (move == 686u /* Revelation Dance */) {
        if (species == 929u /* Oricorio */) {
            for (u32 a = 0x02211DD0u; ; a += 2u) {
                u8 f = bb2_al4_u8(a);
                if (f == 0xFFu) {
                    break;
                }
                if (f == (u8)form) {
                    return bb2_al4_u8(a + 1u);
                }
            }
        }
        return PML_MoveGetParam(move, MOVE_PARAM_TYPE);
    }
    if (move == 904u /* Ivy Cudgel */) {
        if (species == 1051u /* Ogerpon */) {
            for (u32 a = 0x02211DC0u; ; a += 2u) {
                u8 f = bb2_al4_u8(a);
                u8 t = bb2_al4_u8(a + 1u);
                if ((f | t) == 0u) {
                    break;
                }
                if (f == (u8)form) {
                    return t;
                }
            }
        }
        return PML_MoveGetParam(move, MOVE_PARAM_TYPE);
    }
    return PML_MoveGetParam(move, MOVE_PARAM_TYPE);
}

u32 bb2_get_box_pkm_move_type(BoxPkm *pkm, u16 move) {
    if (pkm == NULL || !is_dynamic_type_move(move)) {
        return PML_MoveGetParam(move, MOVE_PARAM_TYPE);
    }
    u16 species = (u16)PML_PkmGetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u16 form = (u16)PML_PkmGetParam(pkm, PKM_PARAM_FORM, NULL);
    u16 item = (u16)PML_PkmGetParam(pkm, PKM_PARAM_ITEM, NULL);
    return resolve_dynamic_move_type(move, species, form, item);
}

u32 bb2_get_party_pkm_move_type(PartyPkm *pkm, u16 move) {
    if (pkm == NULL || !is_dynamic_type_move(move)) {
        return PML_MoveGetParam(move, MOVE_PARAM_TYPE);
    }
    u16 species = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u16 form = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
    u16 item = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_ITEM, NULL);
    return resolve_dynamic_move_type(move, species, form, item);
}

/* ============================================================================
 * 3. Badges, Box Clamps, Bag, Subway, Xtransceiver, Evolution & Battle Recorder
 * ============================================================================ */

u32 bb2_get_total_badge_count(TrainerGameInfoSave *card) {
    u32 count = (card != NULL) ? getBadgeCount(card) : 0u;
    for (u16 flag = 0x3F62u; flag <= 0x3F69u; flag++) {
        uint8_t *byte = bb2_event_work_get_flag_byte(flag);
        if (byte != NULL && ((*byte >> (flag & 7u)) & 1u) != 0u) {
            count++;
        }
    }
    return count;
}

u32 bb2_box_get_available_clamped24(BoxSaveAccessor *box) {
    u32 count = BoxSaveAccessor_GetAvailableBoxCount(box);
    return (count > 24u) ? 24u : count;
}

u32 bb2_box_unlock_clamped24(BoxSaveAccessor *box) {
    if (BoxSaveAccessor_GetAvailableBoxCount(box) < 24u) {
        BoxSaveAccessor_UnlockMoreBoxes(box);
    }
    return bb2_box_get_available_clamped24(box);
}

BOOL bb2_item_get_sell_price_override(u16 item, u32 *outPrice) {
    /* 16-entry { u16 item, u16 price_div_10 } table at AL4 0x0221AD08 */
    for (u32 i = 0; i < 16u; i++) {
        u32 addr = 0x0221AD08u + i * 4u;
        u16 id = bb2_al4_u16(addr);
        if (id == 0u) {
            break;
        }
        if (id == item) {
            if (outPrice != NULL) {
                *outPrice = (u32)bb2_al4_u16(addr + 2u) * 10u;
            }
            return TRUE;
        }
    }
    return FALSE;
}

u32 bb2_item_get_tm_sort_key(u16 item) {
    u32 num = bb2_item_get_tm_display_num(item);
    if (num == 0u) {
        return 0xFFFFu;
    }
    u32 stockTm = PML_ItemGetTMBitMask(item);
    if ((stockTm >= 95u && stockTm <= 100u) || bb2_extra_tmhm_is_hm(item)) {
        return 0x1000u + num;
    }
    return num;
}

u16 bb2_subway_get_partner_obj_code(u32 gender, u32 exState) {
    static const u16 kCustomPartnerObjCodes[5] = { 0x00DFu, 0x00F9u, 0x20A5u, 0x0001u, 0x0004u };
    u16 custom = bb2_get_custom_protagonist_work();
    if (custom >= 1u && custom <= 5u) {
        return kCustomPartnerObjCodes[custom - 1u];
    }
    return FieldPlayer_GetObjCodeByExState(gender, exState);
}

u32 bb2_xtransceiver_doctor_evo_msg(PartyPkm *pkm, u16 species, u32 *outMsgId) {
    u16 form = (pkm != NULL) ? (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL) : 0u;
    s32 fallback = -1;
    for (u32 i = 0; i < 564u; i++) {
        u32 addr = 0x02219BBCu + i * 6u;
        u16 sp = bb2_al4_u16(addr);
        if (sp != species) {
            continue;
        }
        u16 fm = bb2_al4_u16(addr + 2u);
        if (fm == form) {
            if (outMsgId != NULL) {
                *outMsgId = bb2_al4_u16(addr + 4u);
            }
            return TRUE;
        }
        if (fm == 0xFFFFu && fallback < 0) {
            fallback = (s32)i;
        }
    }
    if (fallback >= 0) {
        if (outMsgId != NULL) {
            *outMsgId = bb2_al4_u16(0x02219BBCu + (u32)fallback * 6u + 4u);
        }
        return TRUE;
    }
    return FALSE;
}

u16 bb2_evo_learn_next_move(PartyPkm *pkm, u32 *learnIndex, HeapID heapId) {
    if ((*learnIndex & 0x10000u) == 0u) {
        u32 savedLv = PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL);
        u32 idx = *learnIndex;
        PokemonParty_SetParam(pkm, PKM_PARAM_LEVEL, 0u);
        u16 ret = PokemonParty_LearnNextLevelMove(pkm, &idx, heapId);
        PokemonParty_SetParam(pkm, PKM_PARAM_LEVEL, savedLv);
        if (ret != 0u) {
            *learnIndex = idx;
            return ret;
        }
        *learnIndex = 0x10000u;
    }
    {
        u32 idx = *learnIndex & ~0x10000u;
        u16 ret = PokemonParty_LearnNextLevelMove(pkm, &idx, heapId);
        *learnIndex = idx | 0x10000u;
        return ret;
    }
}

BOOL bb2_evo_is_non_cancellable_method(u8 method) {
    if (method >= 5u && method <= 8u) {
        return TRUE;
    }
    if (method >= 17u && method <= 44u && (((0x09800003u >> (method - 17u)) & 1u) != 0u)) {
        return TRUE;
    }
    return FALSE;
}

BOOL bb2_multicell_get_party_pkm_offset(PartyPkm *pkm, u32 dir, fx32 x, fx32 z, s8 *outDx, s8 *outDy) {
    if (pkm == NULL || ((dir | (u32)x | (u32)z) != 0u)) {
        return FALSE;
    }
    u16 species = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u16 form = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
    const u8 *match = NULL;
    for (u32 i = 0; i < 307u; i++) {
        u32 addr = 0x02205498u + i * 14u;
        if (bb2_al4_u16(addr) == species && bb2_al4_u16(addr + 2u) == form) {
            match = (const u8 *)bb2_al4_ptr(addr, 14u);
            break;
        }
    }
    if (!bb2_dex_is_ext_species(species) && match == NULL) {
        return FALSE;
    }
    if (match != NULL) {
        *outDx = (s8)match[12];
        *outDy = (s8)match[13];
        return TRUE;
    }
    const s8 *ofs = (const s8 *)bb2_al4_ptr(0x02206632u + (u32)(species - 710u) * 2u, 2u);
    if (ofs != NULL) {
        *outDx = ofs[0];
        *outDy = ofs[1];
        return TRUE;
    }
    return FALSE;
}

void bb2_battle_rec_load_pkm_ext(void *src, PartyPkm *dst) {
    BattleRecordTool_LoadPkm((BattleRecordPkm *)src, dst);
    u32 abil = PokemonParty_GetParam(dst, PKM_PARAM_ABILITY, NULL);
    if (abil <= 255u) {
        u32 species = PokemonParty_GetParam(dst, PKM_PARAM_SPECIES, NULL);
        u32 form = PokemonParty_GetParam(dst, PKM_PARAM_FORM, NULL);
        for (u32 param = PERSONAL_ABILITY_1; param <= PERSONAL_ABILITY_HIDDEN; param++) {
            u32 cand = PML_PersonalGetParamSingle(species, form, param);
            if (cand > 255u && (cand & 0xFFu) == abil) {
                PokemonParty_SetParam(dst, PKM_PARAM_ABILITY, cand);
                break;
            }
        }
    }
}

/* ============================================================================
 * 4. Party Menu Custom Items, Forme Changes & Extended Fusion (ov165)
 * ============================================================================ */

s32 bb2_party_mint_find_index(u16 item) {
    for (u32 i = 0; i < 21u; i++) {
        if (bb2_al4_u16(0x02214016u + i * 2u) == item) {
            return (s32)i;
        }
    }
    return -1;
}

BOOL bb2_party_is_custom_item(u16 item) {
    return (item == 823u || item == 770u || item == 771u || item == 812u || bb2_party_mint_find_index(item) >= 0);
}

u32 bb2_party_ability_item_resolve(PartyPkm *pkm, u32 mode, u32 *outNewPid, u32 *outNewHidden) {
    if (pkm == NULL || PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != 0u) {
        return 0u;
    }
    u16 species = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u16 form = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
    u32 a1 = PML_PersonalGetParamSingle(species, form, PERSONAL_ABILITY_1);
    u32 a2 = PML_PersonalGetParamSingle(species, form, PERSONAL_ABILITY_2);
    BOOL hasTwo = (a2 != 0u && a2 != a1);
    u32 origin = PokemonParty_GetParam(pkm, PKM_PARAM_ORIGIN_GAME, NULL);
    u32 bit = (origin <= 19u) ? 0x1u : 0x10000u;
    u32 pid = PokemonParty_GetParam(pkm, PKM_PARAM_PID, NULL);
    u32 hidden = PokemonParty_GetParam(pkm, PKM_PARAM_HIDDEN_ABILITY, NULL);
    u32 curAbil = PokemonParty_GetParam(pkm, PKM_PARAM_ABILITY, NULL);

    if (mode == 0u) { /* Ability Capsule */
        if (hidden != 0u || !hasTwo || bit != 0x10000u) {
            return 0u;
        }
        u32 newPid = pid ^ 0x10000u;
        if (species == SPECIES_WURMPLE) {
            if ((((pid >> 16) % 10u) <= 4u) != (((newPid >> 16) % 10u) <= 4u)) {
                return 0u;
            }
        }
        u32 newAbil = ((newPid & 0x10000u) != 0u) ? a2 : a1;
        if (newAbil == curAbil) {
            return 0u;
        }
        if (outNewPid != NULL) *outNewPid = newPid;
        if (outNewHidden != NULL) *outNewHidden = 0u;
        return newAbil;
    } else { /* Ability Patch */
        u32 newAbil;
        u32 newHidden;
        if (hidden != 0u) {
            newHidden = 0u;
            newAbil = (hasTwo && (pid & bit) != 0u) ? a2 : a1;
        } else {
            u32 aH = PML_PersonalGetParamSingle(species, form, PERSONAL_ABILITY_HIDDEN);
            if (aH == 0u) {
                return 0u;
            }
            newHidden = 1u;
            newAbil = aH;
        }
        if (newAbil == curAbil) {
            return 0u;
        }
        if (outNewPid != NULL) *outNewPid = pid;
        if (outNewHidden != NULL) *outNewHidden = newHidden;
        return newAbil;
    }
}

BOOL bb2_party_custom_item_can_use(PartyPkm *pkm, u16 item) {
    if (pkm == NULL || PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != 0u) {
        return FALSE;
    }
    if (item == 823u /* EV Reset */) {
        for (u32 i = 0; i < 6u; i++) {
            if (PokemonParty_GetParam(pkm, PKM_PARAM_EV_HP + i, NULL) > 0u) {
                return TRUE;
            }
        }
        return FALSE;
    }
    s32 mintIdx = bb2_party_mint_find_index(item);
    if (mintIdx >= 0) {
        u8 targetNature = bb2_al4_u8(0x02214040u + (u32)mintIdx);
        return PokemonParty_GetParam(pkm, PKM_PARAM_NATURE, NULL) != targetNature;
    }
    if (item == 770u || item == 771u) {
        u32 mode = (item == 771u) ? 1u : 0u;
        return bb2_party_ability_item_resolve(pkm, mode, NULL, NULL) != 0u;
    }
    if (item == 812u /* Gold Bottle Cap */) {
        for (u32 i = 0; i < 6u; i++) {
            if (PokemonParty_GetParam(pkm, PKM_PARAM_IV_HP + i, NULL) < 31u) {
                return TRUE;
            }
        }
        return FALSE;
    }
    return FALSE;
}

BOOL bb2_party_custom_item_use(PartyPkm *pkm, u16 item) {
    if (!bb2_party_custom_item_can_use(pkm, item)) {
        return FALSE;
    }
    if (item == 823u) {
        for (u32 i = 0; i < 6u; i++) {
            PokemonParty_SetParam(pkm, PKM_PARAM_EV_HP + i, 0u);
        }
        PokemonParty_RecalcStats(pkm);
        return TRUE;
    }
    s32 mintIdx = bb2_party_mint_find_index(item);
    if (mintIdx >= 0) {
        u8 targetNature = bb2_al4_u8(0x02214040u + (u32)mintIdx);
        PokemonParty_SetNature(pkm, targetNature);
        return TRUE;
    }
    if (item == 770u || item == 771u) {
        u32 mode = (item == 771u) ? 1u : 0u;
        u32 newPid = 0u, newHidden = 0u;
        u32 newAbil = bb2_party_ability_item_resolve(pkm, mode, &newPid, &newHidden);
        if (newAbil == 0u) {
            return FALSE;
        }
        if (mode == 0u) {
            BOOL wasEnc = PokemonParty_DecryptPkm(pkm);
            BoxPkm *bp = PokemonParty_GetBoxPkm(pkm);
            u32 oldPid = bp->pid;
            u8 blocks[4][32];
            for (u32 b = 0; b < 4u; b++) {
                MI_CpuCopy8(PML_PkmGetParamBlockCore(bp, oldPid, b), blocks[b], 32u);
            }
            bp->pid = newPid;
            for (u32 b = 0; b < 4u; b++) {
                MI_CpuCopy8(blocks[b], PML_PkmGetParamBlockCore(bp, newPid, b), 32u);
            }
            PokemonParty_EncryptPkm(pkm, wasEnc);
            PokemonParty_SetParam(pkm, PKM_PARAM_ABILITY, newAbil);
        } else {
            PokemonParty_SetParam(pkm, PKM_PARAM_HIDDEN_ABILITY, newHidden);
            PokemonParty_SetParam(pkm, PKM_PARAM_ABILITY, newAbil);
        }
        return TRUE;
    }
    if (item == 812u) {
        for (u32 i = 0; i < 6u; i++) {
            PokemonParty_SetParam(pkm, PKM_PARAM_IV_HP + i, 31u);
        }
        PokemonParty_RecalcStats(pkm);
        return TRUE;
    }
    return FALSE;
}

BOOL bb2_party_is_level_capped_for_candy(PartyPkm *pkm) {
    u32 badgeMask = 0u;
    GameData *gd = (GameData *)bb2_get_cached_game_data();
    if (gd != NULL) {
        TrainerCardSave *tc = getTrainerCardDataBlkAddress(gd);
        if (tc != NULL) {
            badgeMask = ((const u32 *)tc)[1];
        }
    }
    u32 cap = bb2_get_level_cap(badgeMask);
    if (cap == 0u) {
        return FALSE;
    }
    return PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL) >= cap;
}

BOOL bb2_party_is_infinite_candy(u16 item, HeapID heapId) {
    void *data = PML_ItemReadDataFile(item, ITEM_FILE_DATA, heapId);
    if (data == NULL) {
        return FALSE;
    }
    BOOL res = (PML_ItemGetParam(data, ITEM_PARAM_LEVEL_UP) != 0 &&
                PML_ItemGetParam(data, ITEM_PARAM_PRICE) == 0);
    GFL_HeapFree(data);
    return res;
}

BOOL bb2_party_find_forme_item(u16 item, Bb2FormeItemEntry *out) {
    for (u32 i = 0; i < 11u; i++) {
        if (bb2_al4_u16(0x02214060u + i * 2u) == item) {
            if (out != NULL) {
                out->item = item;
                out->species = bb2_al4_u16(0x02214076u + i * 2u);
                out->cosplayMaskFlag = bb2_al4_u32(0x0221408Cu + i * 4u);
                out->formA = bb2_al4_u8(0x022140B8u + i);
                out->formB = bb2_al4_u8(0x022140C3u + i);
                out->moveA = bb2_al4_u16(0x022140CEu + i * 2u);
                out->moveB = bb2_al4_u16(0x022140E4u + i * 2u);
            }
            return TRUE;
        }
    }
    return FALSE;
}

u16 bb2_party_forme_item_get_move_a(u32 idx) {
    return (idx < 11u) ? bb2_al4_u16(0x022140CEu + idx * 2u) : 0u;
}

u16 bb2_party_forme_item_get_move_b(u32 idx) {
    return (idx < 11u) ? bb2_al4_u16(0x022140E4u + idx * 2u) : 0u;
}

u16 bb2_party_forme_item_get_species(u32 idx) {
    return (idx < 11u) ? bb2_al4_u16(0x02214076u + idx * 2u) : 0u;
}

BOOL bb2_party_find_ext_fusion_item(u16 item, Bb2ExtFusionEntry *out) {
    for (u32 i = 0; i < 6u; i++) {
        u32 addr = 0x022140FAu + i * 14u;
        if (bb2_al4_u16(addr) == item) {
            if (out != NULL) {
                out->item = item;
                out->swapItem = bb2_al4_u16(addr + 2u);
                out->partner0 = bb2_al4_u16(addr + 4u);
                out->partner1 = bb2_al4_u16(addr + 6u);
                out->isSep = bb2_al4_u16(addr + 8u);
                out->hostSpecies = bb2_al4_u16(addr + 10u);
                out->saveSlot = bb2_al4_u16(addr + 12u);
            }
            return TRUE;
        }
    }
    return FALSE;
}

static Bb2ExtFusionSlot *sActiveExtFusionSlot = NULL;

Bb2ExtFusionSlot *bb2_party_get_ext_fusion_slot(u16 saveSlot) {
    return (Bb2ExtFusionSlot *)bb2_get_fusion_slot((int)saveSlot);
}

void bb2_party_set_active_ext_fusion_slot(Bb2ExtFusionSlot *slot) {
    sActiveExtFusionSlot = slot;
}

Bb2ExtFusionSlot *bb2_party_get_active_ext_fusion_slot(void) {
    return sActiveExtFusionSlot;
}

void bb2_party_swap_bag_key_item(BagSave *bag, u16 oldItem, u16 newItem) {
    if (bag == NULL) {
        return;
    }
    u32 max = 0u;
    BagItem *items = BagSave_GetPocketItems(bag, BAG_POCKET_KEY_ITEMS, &max);
    if (items == NULL) {
        return;
    }
    for (u32 i = 0; i < max; i++) {
        if (items[i].item == oldItem) {
            items[i].item = newItem;
            return;
        }
    }
}

/* ============================================================================
 * 5. PWT Extended Tournaments 16..21 & Win Record
 * ============================================================================ */

u16 bb2_pwt_get_extra_win_work_id(u32 extraIdx) {
    static const u16 kExtraWinWorks[6] = { 0x5010u, 0x5016u, 0x5017u, 0x5018u, 0x5014u, 0x5015u };
    return (extraIdx < 6u) ? kExtraWinWorks[extraIdx] : 0x5010u;
}

u8 bb2_pwt_get_extra_open_remap(u32 extraIdx) {
    return (extraIdx < 6u) ? bb2_al4_u8(0x0221B582u + extraIdx) : 6u;
}

u8 bb2_pwt_get_extra_rank(u32 extraIdx) {
    return (extraIdx < 6u) ? bb2_al4_u8(0x0221B57Cu + extraIdx) : 3u;
}

u8 bb2_pwt_get_extra_winrec_gate(u32 extraIdx) {
    return (extraIdx < 6u) ? bb2_al4_u8(0x0221B588u + extraIdx) : 20u;
}

u16 bb2_pwt_get_ext_defeat_flag(u32 extIdx) {
    return (extIdx < 87u) ? bb2_al4_u16(0x0221B58Eu + extIdx * 2u) : 0u;
}

u8 bb2_pwt_get_ext_trainer_class_hi(u32 extIdx) {
    return (extIdx < 87u) ? bb2_al4_u8(0x0221B63Cu + extIdx) : 0u;
}

u16 bb2_pwt_get_trainer_line_base(u32 trainer, u32 version) {
    if (trainer >= 215u) {
        trainer = 0u;
    }
    return bb2_al4_u16(0x0221B694u + (trainer * 2u + (version & 1u)) * 2u);
}

BOOL bb2_pwt_is_ext_trainer_eligible(u32 extraIdx, u32 trainerIdx, u32 playerGender) {
    if (extraIdx >= 6u || trainerIdx > 255u) {
        return FALSE;
    }
    u8 elig = bb2_al4_u8(0x0221B9F0u + extraIdx * 32u + (trainerIdx >> 3));
    if (((elig >> (trainerIdx & 7u)) & 1u) == 0u) {
        return FALSE;
    }
    u32 gIdx = (playerGender != 0u) ? 1u : 0u;
    u8 excl = bb2_al4_u8(0x0221B53Cu + gIdx * 32u + (trainerIdx >> 3));
    if (((excl >> (trainerIdx & 7u)) & 1u) != 0u) {
        return FALSE;
    }
    return TRUE;
}

/* ============================================================================
 * 6. Dynamic Demo3D Scene 0 Loader (ov012 & ov293)
 * ============================================================================ */

#define BB2_DEMO3D_DS_BASE 0x021AB440u
#define BB2_DEMO3D_BUF_MAX 0x2000u

static u8 sDemo3DScene0Buf[BB2_DEMO3D_BUF_MAX] __attribute__((aligned(4)));
static BOOL sDemo3DScene0Loaded = FALSE;

static uintptr_t rebase_demo3d_ptr(u32 rawPtr, u32 size) {
    if (rawPtr >= BB2_DEMO3D_DS_BASE && rawPtr < BB2_DEMO3D_DS_BASE + size) {
        return (uintptr_t)sDemo3DScene0Buf + (uintptr_t)(rawPtr - BB2_DEMO3D_DS_BASE);
    }
    return 0u;
}

void bb2_demo3d_load_scene0(u8 param) {
    u32 fileId = 524u + (u32)param;
    u32 size = GFL_ArcSystemGetDataLength(ARCID_DEMO3D_RESOURCE, fileId);
    if (size == 0u || size > BB2_DEMO3D_BUF_MAX || size < 0x57Cu + 3u * sizeof(Demo3DUnit)) {
        sDemo3DScene0Loaded = FALSE;
        return;
    }
    MI_CpuClear32(sDemo3DScene0Buf, sizeof(sDemo3DScene0Buf));
    GFL_ArcSystemRead(sDemo3DScene0Buf, ARCID_DEMO3D_RESOURCE, fileId);

    /* Rebase DS-RAM 0x021AB440 pointers in units -> variants -> files -> fileIds */
    Demo3DUnit *units = (Demo3DUnit *)(sDemo3DScene0Buf + 0x57Cu);
    for (u32 u = 0; u < 3u; u++) {
        uintptr_t vAddr = rebase_demo3d_ptr((u32)(uintptr_t)units[u].variants, size);
        if (vAddr == 0u) {
            units[u].variants = NULL;
            units[u].count = 0u;
            continue;
        }
        Demo3DVariant *variants = (Demo3DVariant *)vAddr;
        units[u].variants = variants;
        for (u32 v = 0; v < units[u].count; v++) {
            uintptr_t fAddr = rebase_demo3d_ptr((u32)(uintptr_t)variants[v].files, size);
            if (fAddr == 0u) {
                variants[v].files = NULL;
                variants[v].count = 0u;
                continue;
            }
            Demo3DFiles *files = (Demo3DFiles *)fAddr;
            variants[v].files = files;
            for (u32 f = 0; f < variants[v].count; f++) {
                uintptr_t idsAddr = rebase_demo3d_ptr((u32)(uintptr_t)files[f].files, size);
                files[f].files = (idsAddr != 0u) ? (const u16 *)idsAddr : NULL;
            }
        }
    }
    sDemo3DScene0Loaded = TRUE;
}

BOOL bb2_demo3d_get_scene0(const void **outSetup, const void **outCmds,
                           const void **outEndCmds, const void **outUnits,
                           u32 *outUnitCount) {
    if (!sDemo3DScene0Loaded) {
        return FALSE;
    }
    if (outSetup) *outSetup = (const void *)(sDemo3DScene0Buf + 0x000u);
    if (outCmds) *outCmds = (const void *)(sDemo3DScene0Buf + 0x054u);
    if (outEndCmds) *outEndCmds = (const void *)(sDemo3DScene0Buf + 0x554u);
    if (outUnits) *outUnits = (const void *)(sDemo3DScene0Buf + 0x57Cu);
    if (outUnitCount) *outUnitCount = 3u;
    return TRUE;
}
