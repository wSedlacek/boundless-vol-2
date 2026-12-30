#ifndef BB2_TESTBED_H
#define BB2_TESTBED_H

/*
 * Boundless Black 2 debug-only Testbed GameThread hooks.
 * Strictly compiled ONLY when PORT_DEBUG == 1 (`resident-debug`).
 * Compiles to empty inline no-ops in production builds (`PORT_DEBUG == 0`).
 */

#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

#if defined(PORT_DEBUG) && PORT_DEBUG

void BB2_TestbedSeedAI(u32 seed);
void BB2_TestbedClearAI(void);
u32 BB2_TestbedAIRange(u32 range);
u32 BB2_TestbedAIDraws(void);
u32 BB2_TestbedCalculationState(void);
void BB2_TestbedOnGameInit(GameSystem *gsys);
void BB2_TestbedOnFrame(GameSystem *gsys);
void BB2_TestbedOnZoneChanged(u16 zoneId);
void BB2_TestbedOnBattleStart(const BattleSetup *setup);
void BB2_TestbedOnBattleReady(BattleMainModule *mainModule);
void BB2_TestbedOnBattleTick(BattleMainModule *mainModule);
void BB2_TestbedOnBattleEnd(const BattleSetup *setup);
void BB2_TestbedOnBattleTurnStart(void);
void BB2_TestbedOnBattleCommand(u16 cmd, const u32 *args, u16 monSpecies, u16 monHp, u16 monMaxHp, u8 monLevel);
void BB2_TestbedOnBattleMoveStart(u16 moveId, u8 attackerPos, u8 targetPos, u8 variant);
void BB2_TestbedOnBattleMoveEnd(void);
void BB2_TestbedOnBattleEffectStart(u16 effectId);
void BB2_TestbedOnBattleEffectEnd(void);
void BB2_TestbedOnProcChange(s32 overlayId, BOOL starting);
void BB2_TestbedOnScriptStarted(u16 zoneId, u16 scriptId);
void BB2_TestbedOnFlagChanged(u16 flagId, BOOL value);
GameEvent *BB2_TestbedConsumeFieldEvent(GameSystem *gsys, Field *field);

#else

static inline void BB2_TestbedOnGameInit(GameSystem *gsys) { (void)gsys; }
static inline void BB2_TestbedOnFrame(GameSystem *gsys) { (void)gsys; }
static inline void BB2_TestbedOnZoneChanged(u16 zoneId) { (void)zoneId; }
static inline void BB2_TestbedOnBattleStart(const BattleSetup *setup) { (void)setup; }
static inline void BB2_TestbedOnBattleReady(BattleMainModule *mainModule) { (void)mainModule; }
static inline void BB2_TestbedOnBattleTick(BattleMainModule *mainModule) { (void)mainModule; }
static inline void BB2_TestbedOnBattleEnd(const BattleSetup *setup) { (void)setup; }
static inline void BB2_TestbedOnBattleTurnStart(void) {}
static inline void BB2_TestbedOnBattleCommand(u16 cmd, const u32 *args, u16 monSpecies, u16 monHp, u16 monMaxHp, u8 monLevel) {
    (void)cmd; (void)args; (void)monSpecies; (void)monHp; (void)monMaxHp; (void)monLevel;
}
static inline void BB2_TestbedOnBattleMoveStart(u16 moveId, u8 attackerPos, u8 targetPos, u8 variant) {
    (void)moveId; (void)attackerPos; (void)targetPos; (void)variant;
}
static inline void BB2_TestbedOnBattleMoveEnd(void) {}
static inline void BB2_TestbedOnBattleEffectStart(u16 effectId) { (void)effectId; }
static inline void BB2_TestbedOnBattleEffectEnd(void) {}
static inline void BB2_TestbedOnProcChange(s32 overlayId, BOOL starting) { (void)overlayId; (void)starting; }
static inline void BB2_TestbedOnScriptStarted(u16 zoneId, u16 scriptId) { (void)zoneId; (void)scriptId; }
static inline void BB2_TestbedOnFlagChanged(u16 flagId, BOOL value) { (void)flagId; (void)value; }
static inline GameEvent *BB2_TestbedConsumeFieldEvent(GameSystem *gsys, Field *field) {
    (void)gsys; (void)field; return NULL;
}

#endif /* PORT_DEBUG */

#ifdef __cplusplus
}
#endif

#endif /* BB2_TESTBED_H */
