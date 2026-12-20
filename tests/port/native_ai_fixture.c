#include <assert.h>
#include <stdint.h>
#include <string.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
typedef int BOOL;
#define FALSE 0
#define TRUE 1
#define TRAI_LIST_END UINT32_MAX
#define MOVE_PARAM_EFFECT 0

typedef struct { const u8 *pc; } VM;
typedef struct { u32 result, moveId; BOOL commandReturn; } TrainerAIContext;
static union { u32 words[64]; u8 bytes[256]; } script;
static int effect, ended;

static u32 VM_Read32(VM *vm) {
    u32 value;
    assert(vm->pc >= script.bytes && vm->pc + 4 <= script.bytes + sizeof(script));
    memcpy(&value, vm->pc, sizeof(value));
    vm->pc += 4;
    return value;
}
static void VM_Jump(VM *vm, const u8 *destination) {
    assert(destination >= script.bytes && destination < script.bytes + sizeof(script));
    vm->pc = destination;
}
static int GetMoveData(TrainerAIContext *work, u32 move, int parameter) {
    (void)work; (void)move; (void)parameter;
    return effect;
}
static BOOL AIEnd(VM *vm, void *data) {
    (void)vm; (void)data;
    ended++;
    return FALSE;
}

/* Actual rebased function bodies, extracted from the pinned game's source by the test runner. */
#include "ai_functions.inc"

int main(void) {
    TrainerAIContext work = {42, 1, TRUE};
    VM vm;
    memset(&script, 0, sizeof(script));
    script.words[0] = 12; /* relative to pc AFTER reading this word: list begins at byte 16 */
    script.words[1] = 64;
    script.words[3] = TRAI_LIST_END; /* wrong pre-read base lands here */
    script.words[4] = 42;
    script.words[5] = TRAI_LIST_END;
    vm.pc = script.bytes;
    assert(AIIfResultInList(&vm, &work) == TRUE && vm.pc == script.bytes + 72);
    vm.pc = script.bytes;
    assert(AIIfResultNotInList(&vm, &work) == TRUE && vm.pc == script.bytes + 8);
    work.result = 7;
    vm.pc = script.bytes;
    assert(AIIfResultInList(&vm, &work) == TRUE && vm.pc == script.bytes + 8);
    vm.pc = script.bytes;
    assert(AIIfResultNotInList(&vm, &work) == TRUE && vm.pc == script.bytes + 72);

    memset(&script, 0, sizeof(script));
    script.words[0] = 0; /* mode */
    script.words[1] = 1; /* maximum effect */
    script.words[2] = 20; /* after the read, byte 12 + 20 = table at byte 32 */
    script.words[8] = 8;
    script.words[9] = 24;
    effect = 1;
    vm.pc = script.bytes;
    assert(AIJumpByMoveEffect(&vm, &work) == TRUE && vm.pc == script.bytes + 56);
    effect = 0;
    vm.pc = script.bytes;
    assert(AIJumpByMoveEffect(&vm, &work) == TRUE && vm.pc == script.bytes + 40);
    effect = 2;
    vm.pc = script.bytes;
    assert(AIJumpByMoveEffect(&vm, &work) == FALSE && ended == 1);
    effect = 0;
    script.words[0] = 1;
    vm.pc = script.bytes;
    assert(AIJumpByMoveEffect(&vm, &work) == FALSE && ended == 2);
    return 0;
}
