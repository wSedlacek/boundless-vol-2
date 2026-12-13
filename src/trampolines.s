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

@ ============================================================================
@ Feature 3: Difficulty-Driven Edge EXP, Forced Set & OV 140 Options Cleanup
@ ============================================================================

.global Hook_Difficulty_GetLevelCap
.thumb_func
.align 2
Hook_Difficulty_GetLevelCap:
    push {lr}
    bl   c_hook_get_difficulty_level_cap
    pop  {pc}

.global Hook_EdgeEXP_ClampBattleExp
.thumb_func
.align 2
Hook_EdgeEXP_ClampBattleExp:
    push {lr}
    bl   c_hook_clamp_battle_exp_edge
    pop  {pc}

.global Hook_EdgeEXP_ClampExpAtLevel
.thumb_func
.align 2
Hook_EdgeEXP_ClampExpAtLevel:
    push {lr}
    bl   c_hook_clamp_exp_at_level_edge
    pop  {pc}

.global Hook_DexNav_ClampLevel
.thumb_func
.align 2
Hook_DexNav_ClampLevel:
    push {lr}
    bl   c_hook_dexnav_clamp_level
    pop  {pc}

.global Hook_Challenge_GetBattleStyle
.thumb_func
.align 2
Hook_Challenge_GetBattleStyle:
    push {lr}
    bl   c_hook_get_battle_style
    pop  {pc}

.global Hook_Challenge_GetBattleStyle_Nuz
.thumb_func
.align 2
Hook_Challenge_GetBattleStyle_Nuz:
    push {lr}
    bl   c_hook_get_battle_style_nuz
    pop  {pc}

.global Hook_Challenge_NoBattleItems
.thumb_func
.align 2
Hook_Challenge_NoBattleItems:
    @ Caller (OV 167 BattleClient_Create @ 0x021B17C6): r0 = BattleClient* client
    push {lr}
    bl   c_hook_challenge_no_battle_items
    pop  {pc}

.global Hook_OV140_ProcInit
.thumb_func
.align 2
Hook_OV140_ProcInit:
    @ Caller (OV 140 @ 0x0219D4B2): r0=arg0
    push {lr}
    bl   c_hook_ov140_proc_init
    pop  {pc}

.global Hook_OV140_AfterLoad
.thumb_func
.align 2
Hook_OV140_AfterLoad:
    @ Caller (OV 140 @ 0x0219DB72): r0=arg0, r7=OV140 work ptr
    push {lr}
    movs r1, r7
    bl   c_hook_ov140_after_load
    pop  {pc}

.global Hook_OV140_CommitVanilla
.thumb_func
.align 2
Hook_OV140_CommitVanilla:
    push {lr}
    bl   c_hook_ov140_commit_vanilla
    pop  {pc}

.global Hook_OV140_SaveOptions
.thumb_func
.align 2
Hook_OV140_SaveOptions:
    push {lr}
    bl   c_hook_ov140_save_options
    pop  {pc}

@ ============================================================================
@ Feature 4: Portable PC on SELECT Button (OV 36 @ 0x02181840)
@ ============================================================================

.global Hook_PortablePC_CheckSelect
.thumb_func
.align 2
Hook_PortablePC_CheckSelect:
    @ Caller (OV 36 @ 0x02181840): r0=field, r1=gameSys, r2=arg2, [sp+0x4c]=moveState
    ldr  r3, [sp, #0x4c]
    push {lr}
    bl   c_hook_portable_pc_check_select
    pop  {pc}

@ ============================================================================
@ Feature 5: Battle Info HUD Redesign (OV 168 + AL[6] replacement)
@ ============================================================================

.global Hook_BattleInfo_GaugeUpdate
.thumb_func
.align 2
Hook_BattleInfo_GaugeUpdate:
    @ Replaces Collection AL[6] @ 0x022331BC (called by OV 168 @ 0x021DF274 & FastForward @ 0x02232468)
    push {lr}
    bl   c_hook_battle_info_gauge_update
    pop  {pc}

.global Hook_BattleInfo_GaugeExit
.thumb_func
.align 2
Hook_BattleInfo_GaugeExit:
    @ Replaces Collection AL[6] @ 0x02233474 (called by OV 168 @ 0x021DF1C2)
    push {lr}
    bl   c_hook_battle_info_gauge_exit
    pop  {pc}

.global Hook_BattleInfo_DrawMoveTiles
.thumb_func
.align 2
Hook_BattleInfo_DrawMoveTiles:
    @ Replaces Collection AL[6] @ 0x022334B4 (called by OV 168 @ 0x021EAD84)
    push {lr}
    bl   c_hook_battle_info_draw_move_tiles
    pop  {pc}

.global Hook_BattleInfo_GaugeDrawName
.thumb_func
.align 2
Hook_BattleInfo_GaugeDrawName:
    @ Caller (OV 168 @ 0x021F0F82): r0=bmp, r1=xText, r2=yText(5), r3=str, [sp]=font, r4=gauge, r5=entry
    push {r4, r5, r6, lr}
    ldr  r6, [sp, #16]
    sub  sp, #16
    str  r4, [sp, #0]
    str  r5, [sp, #4]
    str  r2, [sp, #8]
    movs r2, r3
    movs r3, r6
    bl   c_hook_gauge_draw_name
    add  sp, #16
    pop  {r4, r5, r6, pc}

.global Hook_BattleInfo_PrintMoveName
.thumb_func
.align 2
Hook_BattleInfo_PrintMoveName:
    @ Caller (OV 168 @ 0x021EDAB6): r0=bmp, r1=x, r2=y, r3=str, [sp]=font
    push {r4, lr}
    ldr  r4, [sp, #8]
    sub  sp, #8
    str  r4, [sp, #0]
    bl   c_hook_print_move_name
    add  sp, #8
    pop  {r4, pc}

.global Hook_BattleInfo_StartTargetSelect
.thumb_func
.align 2
Hook_BattleInfo_StartTargetSelect:
    @ Caller (OV 167 @ 0x021CEF72): r0=lowerScreen, r1=procMon, r2=actionParam
    push {lr}
    bl   c_hook_battle_info_start_target_select
    pop  {pc}

.global Hook_BattleInfo_DrawTargetPanels
.thumb_func
.align 2
Hook_BattleInfo_DrawTargetPanels:
    @ Caller (OV 168 @ 0x021EAE44): r0=work, r1=task, r2=targetParam
    push {lr}
    bl   c_hook_battle_info_draw_target_panels
    pop  {pc}

.global Hook_BattleInfo_PrintTargetName
.thumb_func
.align 2
Hook_BattleInfo_PrintTargetName:
    @ Caller (OV 168 @ 0x021EDD70): r0=bmp, r1=x, r2=y, r3=str, [sp]=font, r4=work, r5=i, r6=param
    push {r4, r5, r6, r7, lr}
    ldr  r7, [sp, #20]
    sub  sp, #20
    str  r7, [sp, #0]
    str  r4, [sp, #4]
    str  r5, [sp, #8]
    str  r6, [sp, #12]
    bl   c_hook_print_target_name
    add  sp, #20
    pop  {r4, r5, r6, r7, pc}

@ ============================================================================
@ Feature 4b: Persistent Season Override (ARM9 @ 0x02034F6C, RTC_GetCurrentSeason)
@ ============================================================================

.global Hook_Season_GetRTC
.thumb_func
.align 2
Hook_Season_GetRTC:
    push {lr}
    bl   c_hook_rtc_get_season
    pop  {pc}

@ ============================================================================
@ Feature 6: Overworld Transient Actor (0xE000..0xEFFF) Save/Load Exclusion
@ ============================================================================

.global Hook_ActorSave_Save
.thumb_func
.align 2
Hook_ActorSave_Save:
    push {lr}
    bl   c_hook_actor_save_save
    pop  {pc}

.global Hook_ActorSave_Load
.thumb_func
.align 2
Hook_ActorSave_Load:
    push {lr}
    bl   c_hook_actor_save_load
    pop  {pc}
