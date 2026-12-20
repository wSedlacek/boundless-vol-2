#include "bw2_addrs.h"

/* Opponent inspection uses the native party summary UI. The parameter owns the
 * read-only state, so opening a normal party screen always clears inspection.
 * All native client lookup, slot rendering, and switch validation remain in BW2.
 */
enum { INSPECT_FLAG_OFFSET = 0x3C, KEY_R = 0x100, KEY_L = 0x200 };
#define NativePlayerClient ((fn_u32_u32)0x021B9175u)
#define NativeMultiBattle ((fn_u32_u32)0x0219BEEDu)
#define NativePartySlot ((fn_void_3ptr)0x021F9AE1u)
#define NativeCanSwitch ((fn_u32_u32)0x021FA0E1u)
#define NativeSwitchMessage ((fn_u32_u32)0x021FA159u)

static uint32_t *inspection_state(uint8_t *parameters) {
    return (uint32_t *)(parameters + INSPECT_FLAG_OFFSET);
}

static uint8_t *party_parameters(void *screen) {
    return *(uint8_t **)screen;
}

uint32_t c_hook_get_client_id(uint32_t context, uint8_t *parameters,
                              uint32_t *client, uint32_t mode) {
    uint32_t selected = NativePlayerClient(context);
    *inspection_state(parameters) = 0;
    if (mode != 0) return selected;
    uint32_t buttons = B2_GCTX_HIDGetHeldKeys();
    if ((buttons & (KEY_L | KEY_R)) == 0) return selected;

    selected = 1;
    if ((buttons & KEY_L) && NativeMultiBattle(client[0]) &&
        **(uint32_t **)client[0] != 0) selected = 3;
    *inspection_state(parameters) = 1;
    return selected;
}

void c_hook_init_slot(void *screen, void *pokemon, uint8_t *slot) {
    NativePartySlot(screen, pokemon, slot);
    if (!pokemon || !*inspection_state(party_parameters(screen))) return;
    /* EXP bars describe the player's growth and have no inspection meaning. */
    for (uint32_t offset = 0x1C; offset <= 0x24; offset += 4)
        *(uint32_t *)(slot + offset) = 0;
}

uint32_t c_hook_check_can_switch(void *screen) {
    return *inspection_state(party_parameters(screen)) ? 7 : NativeCanSwitch((uint32_t)screen);
}

uint32_t c_hook_format_switch_error(uint8_t *screen) {
    if (!*inspection_state(party_parameters(screen)))
        return NativeSwitchMessage((uint32_t)screen);
    void *text = B2_GFL_MsgDataLoadStrbufNew(*(void **)(screen + 0x1EA0), 0x6C);
    B2_GFL_WordSetFormatStrbuf(*(void **)(screen + 0x1EA4),
                             *(void **)(screen + 0x1EA8), text);
    B2_GFL_StrBufFree(text);
    return 0;
}
