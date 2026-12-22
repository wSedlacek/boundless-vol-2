#include "bw2_addrs.h"

typedef struct {
    void *party, *box, *game_data;
    uint8_t source, mode, count, slot, page, padding, result;
} Summary;

typedef struct {
    uint32_t mode, species_form;
    void *pokemon;
    uint32_t reserved[4];
    uint32_t cancelled;
    void *name;
} Keyboard;

typedef Keyboard *(*NewKeyboard)(unsigned, void *, unsigned, void *, unsigned);
typedef void (*Launch)(void *, unsigned, void *, void *);
BW2_THUMB(LaunchApp, Launch);
BW2_THUMB(TouchPressed, fn_u32_2ptr);
BW2_THUMB(PartyFromSave, fn_ptr_ptr);
BW2_THUMB(B2_Status_HandleTouch, fn_void_ptr);
BW2_THUMB(B2_GetProcManagerState, fn_u32_ptr);
BW2_THUMB(B2_NameEntryParam_Free, fn_void_ptr);
BW2_THUMB(B2_Rename_GetSaveData, fn_ptr_ptr);
BW2_THUMB(B2_GetTrainerGameInfo, fn_u32_ptr);
BW2_THUMB(B2_SetupPokemonNameEntry, NewKeyboard);

static Summary *summary;
static unsigned rename_requested;
static Keyboard *keyboard;

// Only the overworld menu's ordinary party Summary can start an edit.
__attribute__((used)) void Hook_Rename_Open(void *sys, unsigned id, void *app, void *param) {
    Summary *args = param;
    summary = 0;
    if (id == 207 && args->source == 1 && args->mode == 0 &&
        args->party == PartyFromSave(B2_GameSys_GetGameData(sys)))
        summary = args;
    LaunchApp(sys, id, app, param);
}

static int editable(uint32_t *screen) {
    return summary && (Summary *)screen[2] == summary && !screen[0x38 / 4];
}

// OV207 calls this after checking button input and animation locks.
// Route the nickname tap through the native Close action so Summary writes
// back the current slot, including changes made with the up/down arrows.
__attribute__((used)) void Hook_Rename_Touch(uint32_t *screen) {
    unsigned x, y;
    if (editable(screen) && TouchPressed(&x, &y) && x >= 174 && y < 18) {
        summary->page = screen[0x58 / 4];
        rename_requested = 1;
        screen[0x24 / 4] = 7;
    }
    B2_Status_HandleTouch(screen);
}

// Keep OV12 waiting while the keyboard and the refreshed Summary run.
// OV12 owns the parameter block until we return zero.
__attribute__((used)) unsigned Hook_Rename_Wait(void *sys) {
    unsigned busy = B2_GetProcManagerState(sys);
    if (busy || !summary) return busy;
    if (keyboard) {
        if (!keyboard->cancelled)
            B2_PokePara_SetParam(keyboard->pokemon, 0x73, (unsigned)keyboard->name);
        B2_NameEntryParam_Free(keyboard);
        keyboard = 0;
        summary->result = 0;
        LaunchApp(sys, 207, (void *)0x021bb6a0, summary);
        return 1;
    }
    if (rename_requested) {
        rename_requested = 0;
        void *pokemon = B2_PokeParty_GetPkm(summary->party, summary->slot);
        // Eggs stay unnamed; reopen Summary so the tap is a no-op.
        if (!pokemon || B2_PokePara_GetParam(pokemon, 0x4Cu, 0u)) {
            summary->result = 0;
            LaunchApp(sys, 207, (void *)0x021bb6a0, summary);
            return 1;
        }
        void *options = B2_Rename_GetSaveData(summary->game_data);
        unsigned style = B2_GetTrainerGameInfo(options);
        keyboard = B2_SetupPokemonNameEntry(4, pokemon, 10, 0, style);
        LaunchApp(sys, 280, (void *)0x021dd940, keyboard);
        return 1;
    }
    summary = 0;
    return 0;
}
