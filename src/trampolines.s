.syntax unified
.thumb
.section .text.entry, "ax", %progbits

@ ============================================================================
@ Layer 1 Base Enhanced — Entry Trampolines (AL[7] @ 0x02236780)
@ Grouped cleanly by feature module matching src/*.c & tools/patch_features.py
@ ============================================================================

.global Hook_BattleScan_GetClientID
.thumb_func
.align 2
Hook_BattleScan_GetClientID:
    @ Caller (OV 167 @ 0x021CF240): r0=btlClient->field4, r4=param, r5=btlClient, r6=mode
    push {r4, lr}
    movs r1, r4
    movs r2, r5
    movs r3, r6
    bl   c_hook_get_client_id
    pop  {r4, pc}

.global Hook_3DBG_SaveBtlFieldStatus
.thumb_func
.align 2
Hook_3DBG_SaveBtlFieldStatus:
    @ Caller (OV 36 @ 0x021A1B08): r0=gameData, r4=zoneID, r5=btlFieldStatus
    push {r4, lr}
    movs r1, r4
    movs r2, r5
    bl   c_hook_save_btl_field_status
    pop  {r4, pc}

.global Hook_3DBG_SetTrainerLocal
.thumb_func
.align 2
Hook_3DBG_SetTrainerLocal:
    @ Caller (OV 36 @ 0x021A1DF6): r0=trClass, r1=bgID, sp+0x18=&btlFieldStatus, r5=trainerID
    add  r2, sp, #0x18
    movs r3, r5
    push {r4, lr}
    bl   c_hook_set_trainer_local
    pop  {r4, pc}

@ ============================================================================
@ Feature: Difficulty Rules, Edge EXP, Options Flags & Overworld Encounters Gate
@ ============================================================================

@ ============================================================================
@ Feature 4: Portable PC on SELECT Button (OV 36 @ 0x02181840)
@ ============================================================================

.global Hook_PortablePC_CheckSelect
.thumb_func
.align 2
Hook_PortablePC_CheckSelect:
    @ Caller (OV 36 @ 0x02181840): r0=field, r1=gameSys, r2=arg2, [sp+0x4c]=moveState
    ldr  r3, [sp, #0x4c]
    push {r4, lr}
    bl   c_hook_portable_pc_check_select
    pop  {r4, pc}

@ ============================================================================
@ Feature 5: Battle Info HUD Redesign (OV 168 + AL[6] replacement)
@ ============================================================================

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

.global Hook_QuickThrow_OnCommitBagItem
.thumb_func
.align 2
Hook_QuickThrow_OnCommitBagItem:
    @ Caller (OV 167 @ 0x021B4100): r0=viewCore, r6=itemId
    push {r4, lr}
    movs r1, r6
    bl   c_hook_quick_throw_on_commit_bag_item
    pop  {r4, pc}

.global Hook_QuickThrow_StartRootMenu
.thumb_func
.align 2
Hook_QuickThrow_StartRootMenu:
    @ Caller (OV 167 @ 0x021B371C): r0=viewCore, r1=mon, r2=canReturn, r3=actionParam, r4=BattleClient*
    push {r4, lr}
    sub  sp, #8
    str  r4, [sp, #0]
    bl   c_hook_quick_throw_start_root_menu
    add  sp, #8
    pop  {r4, pc}

.global Hook_QuickThrow_CheckRootMenu
.thumb_func
.align 2
Hook_QuickThrow_CheckRootMenu:
    @ Caller (OV 167 @ 0x021B3736): r0=viewCore, r4=BattleClient*
    push {r4, lr}
    movs r1, r4
    bl   c_hook_quick_throw_check_root_menu
    pop  {r4, pc}

.global Hook_Infowin_DrawComm
.thumb_func
.align 2
Hook_Infowin_DrawComm:
    @ Caller (ARM9 Infowin_DrawTiles @ 0x0202AAEE -> 0x020454D4, ONLY for IR/ONLINE/WIRELESS)
    @ Skip drawing inactive comm indicators when Quick Throw owns the Infowin center strip.
    push {r0}
    ldr  r0, =g_qt_hide_comm
    ldrb r0, [r0]
    cmp  r0, #0
    pop  {r0}
    beq  .L_infowin_draw_orig
    bx   lr
.align 2
.L_infowin_draw_orig:
    bx   pc
    nop
.arm
    ldr  pc, =0x020454D5
.thumb

@ ============================================================================
@ Feature 4b: Persistent Season Override (ARM9 @ 0x02034F6C, RTC_GetCurrentSeason)
@ ============================================================================

@ ============================================================================
@ Feature 4c: Fake RTC 1h Day Cycle (ARM9 @ 0x02044238 & 0x02044260)
@ ============================================================================

@ ============================================================================
@ Feature 6: Overworld Transient Actor (0xE000..0xEFFF) Save/Load Exclusion
@ ============================================================================

@ ============================================================================
@ Feature 7: 3-Difficulty Trainer Nature / IV / EV / Shiny Override (TR3D)
@ ============================================================================

.global Hook_HiddenGrotto_RespawnChance
.thumb_func
.align 2
Hook_HiddenGrotto_RespawnChance:
    @ Replaces OV 36 @ 0x0218251C BL to AL[4] 0x0221AD90 (HiddenGrotto_ModifyRespawnChance):
    @ Guarantee 100% respawn every 256 steps across all 20 Hidden Grottos!
    movs r0, #100
    bx   lr

@ ============================================================================
@ Feature 8: Backported Stability Fixes (Battle Party Wrap, NewGame/Erase RAM,
@            OV 36 G3DActorSetAnimFrame NULL guard & FindScriptActor SELF)
@ ============================================================================

.global Hook_OV287_LoadWrapAbilityDesc
.thumb_func
.align 2
Hook_OV287_LoadWrapAbilityDesc:
    @ Caller (OV 287 @ 0x021F6308): r0=msgData, r1=abilityId, r5=BattlePartyListWork*
    push {r4, lr}
    movs r2, r5
    bl   c_hook_ov287_load_wrap_ability_desc
    pop  {r4, pc}

.global Hook_OV287_LoadWrapMoveDesc
.thumb_func
.align 2
Hook_OV287_LoadWrapMoveDesc:
    @ Caller (OV 287 @ 0x021F6688): r0=msgData, r1=moveDescId, r5=BattlePartyListWork*, r6=windowIdx
    push {r4, lr}
    movs r2, r5
    movs r3, r6
    bl   c_hook_ov287_load_wrap_move_desc
    pop  {r4, pc}

@ ============================================================================
@ Features: Quick Save, UI Theme (Black 2 / White 2) & 8-Color Accent Theme
@ ============================================================================

.global Hook_Clact_SetupPlttRange
.thumb_func
.align 2
Hook_Clact_SetupPlttRange:
    @ Caller (ARM9 @ 0x0204BC2C): r0=mgr, r1=idx, r2=rawFile, r3=vramType, [sp+0..8]=offset,start,count
    push {r4, r5, r6, lr}
    ldr  r4, [sp, #16]
    ldr  r5, [sp, #20]
    ldr  r6, [sp, #24]
    sub  sp, #16
    str  r4, [sp, #0]
    str  r5, [sp, #4]
    str  r6, [sp, #8]
    bl   c_hook_clact_setup_pltt_range
    add  sp, #16
    pop  {r4, r5, r6, pc}

.global Hook_StartMenu_LoadBG_Tail
.thumb_func
.align 2
Hook_StartMenu_LoadBG_Tail:
    @ Caller (OV 162 @ 0x0219E6F8): r0..r3, [sp+0]=size, [sp+4]=heapId
    push {r4, r5, lr}
    ldr  r4, [sp, #12]
    ldr  r5, [sp, #16]
    sub  sp, #12
    str  r4, [sp, #0]
    str  r5, [sp, #4]
    bl   c_hook_start_menu_load_bg_tail
    add  sp, #12
    pop  {r4, r5, pc}

.global Hook_StartMenu_PrintPlayerName
.thumb_func
.align 2
Hook_StartMenu_PrintPlayerName:
    @ Caller (OV 162 @ 0x0219E934): r0..r3, [sp+0]=str, [sp+4]=font, [sp+8]=origColor
    push {r4, r5, r6, lr}
    ldr  r4, [sp, #16]
    ldr  r5, [sp, #20]
    ldr  r6, [sp, #24]
    sub  sp, #16
    str  r4, [sp, #0]
    str  r5, [sp, #4]
    str  r6, [sp, #8]
    bl   c_hook_start_menu_print_player_name
    add  sp, #16
    pop  {r4, r5, r6, pc}

.global Hook_TC_GetFrontChar_r5
.thumb_func
.align 2
Hook_TC_GetFrontChar_r5:
    push {r4, lr}
    movs r1, r5
    bl   c_hook_tc_get_front_char
    pop  {r4, pc}

.global Hook_TC_GetFrontScreen_r5
.thumb_func
.align 2
Hook_TC_GetFrontScreen_r5:
    push {r4, lr}
    movs r1, r5
    bl   c_hook_tc_get_front_screen
    pop  {r4, pc}

.global Hook_TC_GetFrontScreen_r4
.thumb_func
.align 2
Hook_TC_GetFrontScreen_r4:
    push {r4, lr}
    movs r1, r4
    bl   c_hook_tc_get_front_screen
    pop  {r4, pc}

@ ============================================================================
@ Feature 9: In-Game Mega / Primal / Ultra / Gigantamax Pokédex Hooks (AL[4])
@ ============================================================================

@ ============================================================================
@ Feature 13: Bag Auto-Sort (OV 142 Field Bag + OV 286 Battle Bag)
@ ============================================================================

.global Hook_Bag_InitAutoSort
.thumb_func
.align 2
Hook_Bag_InitAutoSort:
    @ Caller (OV 142 @ 0x0219C4BA): r0=bag, r4=ItemMenuWork* work
    push {r4, lr}
    movs r1, r4
    bl   c_hook_bag_init_autosort
    pop  {r4, pc}

.global Hook_BattleBag_AutoSort
.thumb_func
.align 2
Hook_BattleBag_AutoSort:
    @ Caller (OV 286 @ 0x021F4D5E): r0=arcId(0xE4), r1=fileId(0), r2=heapId, r6=BattleBagWork* work
    push {r4, lr}
    movs r3, r6
    bl   c_hook_battle_bag_autosort
    pop  {r4, pc}

@ ============================================================================
@ Feature 14: Post-Capture Full-Party Swap (OV 12 / OV 166 / OV 297 / OV 165)
@ ============================================================================

.global Hook_CapSwap_OV166_LoadBoxMsg
.thumb_func
.align 2
Hook_CapSwap_OV166_LoadBoxMsg:
    @ Caller (OV 166 @ 0x0219D040): r0=msgData, r1=msgId(0xB1/0xB2), r5=ov166Param
    push {r4, lr}
    movs r2, r5
    bl   c_hook_capswap_ov166_load_box_msg
    pop  {r4, pc}

.global Hook_CapSwap_OV297_FormatPrompt
.thumb_func
.align 2
Hook_CapSwap_OV297_FormatPrompt:
    @ Caller (OV 297 @ 0x021F4932): r0=wordset, r1=dstStrBuf, r2=srcTemplate, r5=msgWork, r6=msgData
    push {lr}
    sub  sp, #4
    str  r6, [sp, #0]
    movs r3, r5
    bl   c_hook_capswap_ov297_format_prompt
    add  sp, #4
    pop  {pc}

