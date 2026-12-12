.syntax unified
.thumb
.section .text.entry, "ax", %progbits

@ ============================================================================
@ Fixed entry trampolines at the start of 0x02232080
@ ============================================================================

.global Hook_BattleScan_GetClientID
.thumb_func
.align 2
Hook_BattleScan_GetClientID:
    @ Caller (OV 167 @ 0x021CF240): r0=btlClient->field4, r4=param, r5=btlClient, r6=mode
    push {lr}
    movs r1, r4
    movs r2, r5
    movs r3, r6
    bl   c_hook_get_client_id
    pop  {pc}

.global Hook_BattleScan_InitSlot
.thumb_func
.align 2
Hook_BattleScan_InitSlot:
    @ Caller (OV 287 @ 0x021F9D10/D4E/D76): r0=work, r1=pkm, r2=slot
    push {lr}
    bl   c_hook_init_slot
    pop  {pc}

.global Hook_BattleScan_CheckCanSwitch
.thumb_func
.align 2
Hook_BattleScan_CheckCanSwitch:
    @ Caller (OV 287 @ 0x021F6CF8, 0x021FA170): r0=work
    push {lr}
    bl   c_hook_check_can_switch
    pop  {pc}

.global Hook_BattleScan_FormatSwitchError
.thumb_func
.align 2
Hook_BattleScan_FormatSwitchError:
    @ Caller (OV 287 @ 0x021F8C32): r0=work
    push {lr}
    bl   c_hook_format_switch_error
    pop  {pc}

.global Hook_3DBG_SaveBtlFieldStatus
.thumb_func
.align 2
Hook_3DBG_SaveBtlFieldStatus:
    @ Caller (OV 36 @ 0x021A1B08): r0=gameData, r4=zoneID, r5=btlFieldStatus
    push {lr}
    movs r1, r4
    movs r2, r5
    bl   c_hook_save_btl_field_status
    pop  {pc}

.global Hook_3DBG_SetTrainerLocal
.thumb_func
.align 2
Hook_3DBG_SetTrainerLocal:
    @ Caller (OV 36 @ 0x021A1DF6): r0=trClass, r1=bgID, sp+0x18=&btlFieldStatus, r5=trainerID
    add  r2, sp, #0x18
    movs r3, r5
    push {lr}
    bl   c_hook_set_trainer_local
    pop  {pc}
