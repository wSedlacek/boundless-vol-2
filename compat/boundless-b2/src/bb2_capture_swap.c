#include "bb2_capture_swap.h"
#include "bb2_jukebox.h"

#include "types.h"
#include "app/party_list/party_list.h"
#include "app/pokedex/pokedex_registration.h"
#include "app/pokemon_status/pokemon_status.h"
#include "battle/battle_result.h"
#include "constants/arc.h"
#include "constants/sound.h"
#include "constants/text_banks.h"
#include "field/encounter/encounter.h"
#include "field/encounter/encounter_event_wild_battle.h"
#include "field/map/map.h"
#include "gfl/gfl_gf_standard.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/task/task_gf_overlay.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "pml/pml_pokemon_party.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_field_event.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_word_set.h"

#include <string.h>

#if defined(SDK_PORT_3DS)
extern void LiveSyncGame_BeginCatchStore(void);
extern void LiveSyncGame_EndCatchStore(void);
extern void LiveSyncGame_OnPokemonCaught(GameData *gameData, PartyPkm *pkm, BOOL isNewDex, BOOL toBox, u32 boxIndex);
#endif

extern GameEvent *BB2_EventWildBattleCall_CreateStaticCore(EncounterSystem *encSys, u16 species, u8 level, u8 form,
                                                           u16 flags);

#define BB2_PKM_PARAM_SIZE 0xDCu

/* UTF-16 templates (0xFFFE = newline, 0xFFFF = terminator, 0xF000 0x0102 0x0001 0x0000 = WordSet[0]) */
static const u16 sStrAskSwap[] = {
    'Y','o','u','r',' ','p','a','r','t','y',' ','i','s',' ','f','u','l','l','!',
    0xFFFEu,
    'A','d','d',' ',
    0xF000u, 0x0102u, 0x0001u, 0x0000u,
    ' ','t','o',' ','y','o','u','r',' ','p','a','r','t','y','?',
    0xFFFFu,
};

static const u16 sStrAddedToParty[] = {
    0xF000u, 0x0102u, 0x0001u, 0x0000u,
    ' ','w','a','s',' ','a','d','d','e','d',' ','t','o',
    0xFFFEu,
    'y','o','u','r',' ','p','a','r','t','y','!',
    0xFFFFu,
};

static const u16 sStrStaticReroll[] = {
    'M','e','e','t',' ','t','h','e',' ','P','o','k',0x00E9u,'m','o','n',' ','a','g','a','i','n','?',
    0xFFFFu,
};

typedef struct {
    u32 caughtPkm[BB2_PKM_PARAM_SIZE / 4u];
    u32 swappedPkm[BB2_PKM_PARAM_SIZE / 4u];
    u16 destBox;
    u16 boxMsgId;
    u16 winBgm;
    bool fullPartyArmed;
    bool pending;
    bool isNewDex;
    u8 promptMode;
    bool inPokelist;
} CapSwapState;

static CapSwapState sCapSwap;

typedef struct {
    GameSystem *gsys;
    GameData *gameData;
    StringBuf *boxMsg;
    PokemonListParam *partyListParam;
    PokemonStatusParam *summaryParam;
    PokedexRegistrationParam dexParam;
} CapSwapEventWork;

void bb2_capswap_reset(void)
{
    memset(&sCapSwap, 0, sizeof(sCapSwap));
    sCapSwap.boxMsgId = 0xB1u;
    sCapSwap.winBgm = (u16)SEQ_BGM_WIN1;
}

void bb2_capswap_note_win_bgm(uint16_t bgm_id)
{
    if (bgm_id != 0u && bgm_id != 0xFFFFu) {
        sCapSwap.winBgm = bgm_id;
    }
}

bool bb2_capswap_begin_full_party(void *game_data, uint16_t box_msg_id, int *out_box)
{
    GameData *gd = (GameData *)game_data;
    if (gd == NULL) {
        sCapSwap.fullPartyArmed = false;
        return false;
    }
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gd);
    int box = BoxSaveAccessor_GetLastOpenedBox(boxes);
    int slot = 0;
    if (!BoxSaveAccessor_GetNextFreeBoxSlot(boxes, &box, &slot)) {
        sCapSwap.fullPartyArmed = false;
        return false;
    }
    sCapSwap.destBox = (u16)box;
    sCapSwap.boxMsgId = box_msg_id;
    sCapSwap.fullPartyArmed = true;
    if (out_box != NULL) {
        *out_box = box;
    }
    return true;
}

bool bb2_capswap_stash_caught(const void *party_pkm, bool is_new_dex)
{
    if (!sCapSwap.fullPartyArmed || party_pkm == NULL) {
        return false;
    }
    memcpy(sCapSwap.caughtPkm, party_pkm, BB2_PKM_PARAM_SIZE);
    sCapSwap.fullPartyArmed = false;
    sCapSwap.pending = true;
    sCapSwap.isNewDex = is_new_dex;
    return true;
}

bool bb2_capswap_is_pending(void)
{
    return sCapSwap.pending;
}

bool bb2_capswap_is_in_pokelist(void)
{
    return sCapSwap.inPokelist;
}

uint8_t bb2_capswap_get_prompt_mode(void)
{
    return sCapSwap.promptMode;
}

bool bb2_capswap_suppress_cry(void)
{
    return sCapSwap.promptMode == BB2_PROMPT_SHOW_SWAPPED_MSG ||
           sCapSwap.promptMode == BB2_PROMPT_SHOW_TRANSFER_ONLY ||
           sCapSwap.promptMode == BB2_PROMPT_STATIC_REROLL;
}

bool bb2_capswap_format_prompt(void *wordset, void *dst_strbuf, void *msg_data,
                               void *box_data, uint32_t dest_box, uint8_t *out_skip_yesno)
{
    u8 mode = sCapSwap.promptMode;
    if (mode == BB2_PROMPT_NORMAL) {
        return false;
    }
    WordSet *ws = (WordSet *)wordset;
    StringBuf *dst = (StringBuf *)dst_strbuf;
    MessageData *md = (MessageData *)msg_data;

    if (mode == BB2_PROMPT_ASK_SWAP) {
        StringBuf *tpl = GFL_StringBufCreate(64, HEAPID_POKEDEX_REGISTRATION);
        if (out_skip_yesno != NULL) *out_skip_yesno = 0u;
        loadPokemonNicknameToStringBuffer(ws, 0, (PartyPkm *)sCapSwap.caughtPkm);
        GFL_StringBufLoadString(tpl, sStrAskSwap);
        GFL_WordSetFormatStringBuffer(ws, dst, tpl);
        GFL_StringBufFree(tpl);
        return true;
    }
    if (mode == BB2_PROMPT_SHOW_SWAPPED_MSG) {
        StringBuf *tpl = GFL_StringBufCreate(64, HEAPID_POKEDEX_REGISTRATION);
        if (out_skip_yesno != NULL) *out_skip_yesno = 1u;
        loadPokemonNicknameToStringBuffer(ws, 0, (PartyPkm *)sCapSwap.caughtPkm);
        GFL_StringBufLoadString(tpl, sStrAddedToParty);
        GFL_WordSetFormatStringBuffer(ws, dst, tpl);
        GFL_StringBufFree(tpl);
        return true;
    }
    if (mode == BB2_PROMPT_SHOW_TRANSFER_ONLY) {
        if (out_skip_yesno != NULL) *out_skip_yesno = 1u;
        loadPokemonNicknameToStringBuffer(ws, 0, (PartyPkm *)sCapSwap.caughtPkm);
        loadBoxNameForDisplay(ws, 1, (BoxSaveAccessor *)box_data, dest_box);
        StringBuf *tpl = GFL_MessageDataLoadStringBufferNew(md, sCapSwap.boxMsgId);
        if (tpl != NULL) {
            GFL_WordSetFormatStringBuffer(ws, dst, tpl);
            GFL_StringBufFree(tpl);
            return true;
        }
        return false;
    }
    if (mode == BB2_PROMPT_STATIC_REROLL) {
        if (out_skip_yesno != NULL) *out_skip_yesno = 0u;
        GFL_StringBufLoadString(dst, sStrStaticReroll);
        return true;
    }
    return false;
}

static u32 find_dest_box(BoxSaveAccessor *boxes, u32 fallback)
{
    int box = BoxSaveAccessor_GetLastOpenedBox(boxes);
    int slot = 0;
    if (BoxSaveAccessor_GetNextFreeBoxSlot(boxes, &box, &slot)) {
        return (u32)box;
    }
    return fallback;
}

static StringBuf *load_box_transfer_msg(HeapID heapId, u32 msgId)
{
    MessageData *md = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_POKEDEX_DETAIL, heapId);
    if (md == NULL) {
        return NULL;
    }
    StringBuf *str = GFL_MessageDataLoadStringBufferNew(md, msgId);
    GFL_MessageDataFree(md);
    return str;
}

static void free_work_box_msg(CapSwapEventWork *w)
{
    if (w->boxMsg != NULL) {
        GFL_StringBufFree(w->boxMsg);
        w->boxMsg = NULL;
    }
}

/* The field has already closed and battle return has finished. Keep the
 * message and menu parameters on the event heap across child overlays. */
static void launch_ov297(GameEvent *event, CapSwapEventWork *w, PartyPkm *mon,
                         BoxSaveAccessor *boxes, u8 promptMode)
{
    u32 destBox = find_dest_box(boxes, sCapSwap.destBox);
    sCapSwap.destBox = (u16)destBox;
    free_work_box_msg(w);
    if (promptMode != BB2_PROMPT_SHOW_TRANSFER_ONLY) {
        w->boxMsg = load_box_transfer_msg(HEAPID_GAME_EVENT, sCapSwap.boxMsgId);
    }
    w->dexParam.mode = 1;
    w->dexParam.pkm = mon;
    w->dexParam.nationalDex = FALSE;
    w->dexParam.boxMessage = w->boxMsg;
    w->dexParam.boxes = boxes;
    w->dexParam.box = destBox;
    w->dexParam.gameData = w->gameData;
    w->dexParam.nickname = 0;
    sCapSwap.promptMode = promptMode;
    GSYS_QueueProcAsEvent(event, OVERLAY_POKEDEX_REGISTRATION, &POKEDEX_REGISTRATION_PROC_FUNCTIONS, &w->dexParam);
}

static void notify_caught_store(GameData *gd, PartyPkm *caught, bool toBox, u32 destBox)
{
#if defined(SDK_PORT_3DS)
    LiveSyncGame_OnPokemonCaught(gd, caught, sCapSwap.isNewDex ? TRUE : FALSE, toBox ? TRUE : FALSE, destBox);
#else
    (void)gd; (void)caught; (void)toBox; (void)destBox;
#endif
}

static void deposit_to_box(BoxSaveAccessor *boxes, PartyPkm *pkm)
{
#if defined(SDK_PORT_3DS)
    LiveSyncGame_BeginCatchStore();
#endif
    BoxSaveAccessor_InsertPkm(boxes, PokemonParty_GetBoxPkm(pkm));
#if defined(SDK_PORT_3DS)
    LiveSyncGame_EndCatchStore();
#endif
}

static GameEventReturnCode capswap_event_callback(GameEvent *event, u32 *state, void *data)
{
    CapSwapEventWork *w = (CapSwapEventWork *)data;
    GameData *gd = w->gameData;
    PokemonParty *party = GameData_GetParty(gd);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gd);

    switch (*state) {
    case 0:
        if (!sCapSwap.pending) {
            return GAMEEVENT_DONE;
        }
        if (bb2_jukebox_get_track() == 0u && !GFL_SoundBGMIsPlaying()) {
            u16 bgm = (sCapSwap.winBgm != 0u && sCapSwap.winBgm != 0xFFFFu) ? sCapSwap.winBgm : (u16)SEQ_BGM_WIN1;
            GFL_SoundBGMPlay(bgm, SND_CHANNEL_MASK_ALL);
        }
        launch_ov297(event, w, (PartyPkm *)sCapSwap.caughtPkm, boxes, BB2_PROMPT_ASK_SWAP);
        *state = 1;
        return GAMEEVENT_CONTINUE;

    case 1:
        sCapSwap.promptMode = BB2_PROMPT_NORMAL;
        free_work_box_msg(w);
        if (w->dexParam.nickname != 0) {
            PokemonListParam *pl = PokemonListParam_Create(gd, PARTY_LIST_MODE_DAY_CARE, party, HEAPID_GAME_EVENT);
            PokemonStatusParam *sum = GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(PokemonStatusParam), TRUE, "bb2_cs", 1);
            if (pl != NULL && sum != NULL) {
                MI_CpuFill8(sum, 0, sizeof(PokemonStatusParam));
                sum->party = party;
                sum->gameData = gd;
                sum->dataType = PSTATUS_DATA_PARTY;
                sum->mode = PSTATUS_MODE_1;
                sum->partyCount = (u8)PokemonParty_GetPkmCount(party);
                sum->isNationalDex = PokemonDex_IsNationalObtained(GameData_GetPokedex(gd));
                w->partyListParam = pl;
                w->summaryParam = sum;
                sCapSwap.inPokelist = true;
                GameEvent_ChainNext(event, EventPokemonList_Create(w->gsys, NULL, pl, sum));
                *state = 2;
                return GAMEEVENT_CONTINUE;
            }
            if (pl != NULL) GFL_HeapFree(pl);
            if (sum != NULL) GFL_HeapFree(sum);
        }
        deposit_to_box(boxes, (PartyPkm *)sCapSwap.caughtPkm);
        notify_caught_store(gd, (PartyPkm *)sCapSwap.caughtPkm, true, sCapSwap.destBox);
        sCapSwap.pending = false;
        return GAMEEVENT_DONE;

    case 2: {
        u32 slot = (w->partyListParam != NULL) ? w->partyListParam->index : 6u;
        sCapSwap.inPokelist = false;
        if (w->partyListParam != NULL) {
            GFL_HeapFree(w->partyListParam);
            w->partyListParam = NULL;
        }
        if (w->summaryParam != NULL) {
            GFL_HeapFree(w->summaryParam);
            w->summaryParam = NULL;
        }
        sCapSwap.pending = false;

        if (slot < 6u) {
            PartyPkm *oldMon = PokemonParty_GetPkm(party, slot);
            memcpy(sCapSwap.swappedPkm, oldMon, BB2_PKM_PARAM_SIZE);
            deposit_to_box(boxes, (PartyPkm *)sCapSwap.swappedPkm);
#if defined(SDK_PORT_3DS)
            LiveSyncGame_BeginCatchStore();
#endif
            memcpy(oldMon, sCapSwap.caughtPkm, BB2_PKM_PARAM_SIZE);
            PokemonParty_SetSlotExists(party, slot, TRUE);
#if defined(SDK_PORT_3DS)
            LiveSyncGame_EndCatchStore();
#endif
            notify_caught_store(gd, oldMon, false, 0u);
            launch_ov297(event, w, (PartyPkm *)sCapSwap.swappedPkm, boxes, BB2_PROMPT_SHOW_SWAPPED_MSG);
        } else {
            deposit_to_box(boxes, (PartyPkm *)sCapSwap.caughtPkm);
            notify_caught_store(gd, (PartyPkm *)sCapSwap.caughtPkm, true, sCapSwap.destBox);
            launch_ov297(event, w, (PartyPkm *)sCapSwap.caughtPkm, boxes, BB2_PROMPT_SHOW_TRANSFER_ONLY);
        }
        *state = 3;
        return GAMEEVENT_CONTINUE;
    }

    default:
        sCapSwap.promptMode = BB2_PROMPT_NORMAL;
        free_work_box_msg(w);
        return GAMEEVENT_DONE;
    }
}

void *bb2_capswap_create_event(void *gsys, void *game_data)
{
    GameEvent *ev = GameEvent_Create((GameSystem *)gsys, NULL, capswap_event_callback, sizeof(CapSwapEventWork));
#if defined(SDK_PORT_3DS)
    if (ev != NULL) {
        GameEvent_HoldNormalSpeed(ev);
    }
#endif
    CapSwapEventWork *w = (CapSwapEventWork *)GameEvent_GetData(ev);
    MI_CpuFill8(w, 0, sizeof(CapSwapEventWork));
    w->gsys = (GameSystem *)gsys;
    w->gameData = (GameData *)game_data;
    return ev;
}

/* ============================================================================
 * Collection r28/r29 Static Re-roll
 * ============================================================================ */

typedef struct {
    GameSystem *gsys;
    u16 species;
    u8 level;
    u8 form;
    u16 flags;
    PokedexRegistrationParam dexParam;
} StaticRerollWork;

static GameEventReturnCode static_reroll_callback(GameEvent *event, u32 *state, void *data)
{
    StaticRerollWork *w = (StaticRerollWork *)data;
    GameData *gd = GSYS_GetGameData(w->gsys);

    switch (*state) {
    case 0: {
        EncounterSystem *encSys = Field_GetEncounterSystem(GSYS_GetField(w->gsys));
        GameEvent *battle = BB2_EventWildBattleCall_CreateStaticCore(encSys, w->species, w->level, w->form, w->flags);
        GameEvent_ChainNext(event, battle);
        *state = 1;
        return GAMEEVENT_CONTINUE;
    }

    case 1:
        if (GameData_GetLastBattleResult(gd) != BATTLE_RESULT_FLEE ||
            PokemonParty_GetPkmCount(GameData_GetParty(gd)) == 0) {
            return GAMEEVENT_DONE;
        }
        MI_CpuFill8(&w->dexParam, 0, sizeof(w->dexParam));
        w->dexParam.mode = 1;
        w->dexParam.pkm = PokemonParty_GetPkm(GameData_GetParty(gd), 0);
        w->dexParam.boxes = GameData_GetBoxSaveAccessor(gd);
        w->dexParam.gameData = gd;
        sCapSwap.promptMode = BB2_PROMPT_STATIC_REROLL;
        /* The field is open again by now. It has to close for the prompt: on maps with the largest heaps
         * (Bell Tower's roof) there isn't room for both. */
        GameEvent_ChainNext(event, EventFieldSubprocessCall_Create(w->gsys, GSYS_GetField(w->gsys),
                                                                   OVERLAY_POKEDEX_REGISTRATION,
                                                                   &POKEDEX_REGISTRATION_PROC_FUNCTIONS, &w->dexParam));
#if defined(SDK_PORT_3DS)
        if (GSYS_GetNowEvent(w->gsys) != NULL) {
            GameEvent_HoldNormalSpeed(GSYS_GetNowEvent(w->gsys));
        }
#endif
        *state = 2;
        return GAMEEVENT_CONTINUE;

    case 2:
        sCapSwap.promptMode = BB2_PROMPT_NORMAL;
        if (w->dexParam.nickname == 0) {
            return GAMEEVENT_DONE;
        }
        /* YES: fade back to field, then wait for A before restarting with a fresh shiny roll */
        GameEvent_ChainNext(event, CallFieldMapEntranceInTransition(w->gsys, GSYS_GetField(w->gsys),
                                                                    FIELD_TRANSITION_FADE_BLACK, 0, 1, 0, 0));
        *state = 3;
        return GAMEEVENT_CONTINUE;

    case 3: {
        u32 pressed = GCTX_HIDGetPressedKeys();
        if (pressed & PAD_BUTTON_A) {
            *state = 0;
            return GAMEEVENT_CONTINUE;
        }
        if (pressed & PAD_BUTTON_B) {
            return GAMEEVENT_DONE;
        }
        return GAMEEVENT_CONTINUE;
    }

    default:
        return GAMEEVENT_DONE;
    }
}

void *bb2_static_reroll_wrap_event(void *gsys, void *field,
                                   uint16_t species, uint8_t level, uint8_t form, uint16_t flags)
{
    GameEvent *ev = GameEvent_Create((GameSystem *)gsys, NULL, static_reroll_callback, sizeof(StaticRerollWork));
    StaticRerollWork *w = (StaticRerollWork *)GameEvent_GetData(ev);
    MI_CpuFill8(w, 0, sizeof(StaticRerollWork));
    w->gsys = (GameSystem *)gsys;
    (void)field;
    w->species = species;
    w->level = level;
    w->form = form;
    w->flags = flags;
    return ev;
}
