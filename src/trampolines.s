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
    push {r4, lr}
    movs r1, r4
    movs r2, r5
    movs r3, r6
    bl   c_hook_get_client_id
    pop  {r4, pc}

.global Hook_BattleScan_InitSlot
.thumb_func
.align 2
Hook_BattleScan_InitSlot:
    @ Caller (OV 287 @ 0x021F9D10/D4E/D76): r0=work, r1=pkm, r2=slot
    push {r4, lr}
    bl   c_hook_init_slot
    pop  {r4, pc}

.global Hook_BattleScan_CheckCanSwitch
.thumb_func
.align 2
Hook_BattleScan_CheckCanSwitch:
    @ Caller (OV 287 @ 0x021F6CF8, 0x021FA170): r0=work
    push {r4, lr}
    bl   c_hook_check_can_switch
    pop  {r4, pc}

.global Hook_BattleScan_FormatSwitchError
.thumb_func
.align 2
Hook_BattleScan_FormatSwitchError:
    @ Caller (OV 287 @ 0x021F8C32): r0=work
    push {r4, lr}
    bl   c_hook_format_switch_error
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
@ Feature 3: Difficulty-Driven Edge EXP, Forced Set & OV 140 Options Cleanup
@ ============================================================================

.global Hook_Difficulty_GetLevelCap
.thumb_func
.align 2
Hook_Difficulty_GetLevelCap:
    push {r4, lr}
    bl   c_hook_get_difficulty_level_cap
    pop  {r4, pc}

.global Hook_EdgeEXP_ClampBattleExp
.thumb_func
.align 2
Hook_EdgeEXP_ClampBattleExp:
    push {r4, lr}
    bl   c_hook_clamp_battle_exp_edge
    pop  {r4, pc}

.global Hook_EdgeEXP_ClampExpAtLevel
.thumb_func
.align 2
Hook_EdgeEXP_ClampExpAtLevel:
    push {r4, lr}
    bl   c_hook_clamp_exp_at_level_edge
    pop  {r4, pc}

.global Hook_DexNav_ClampLevel
.thumb_func
.align 2
Hook_DexNav_ClampLevel:
    push {r4, lr}
    bl   c_hook_dexnav_clamp_level
    pop  {r4, pc}

.global Hook_Challenge_GetBattleStyle
.thumb_func
.align 2
Hook_Challenge_GetBattleStyle:
    push {r4, lr}
    bl   c_hook_get_battle_style
    pop  {r4, pc}

.global Hook_Challenge_NoBattleItems
.thumb_func
.align 2
Hook_Challenge_NoBattleItems:
    @ Caller (OV 167 BattleClient_Create @ 0x021B17C6): r0 = BattleClient* client
    push {r4, lr}
    bl   c_hook_challenge_no_battle_items
    pop  {r4, pc}

.global Hook_Collection_GetOptionFlags
.thumb_func
.align 2
Hook_Collection_GetOptionFlags:
    @ Replaces Collection AL[6] @ 0x02232088: defaults Battle Info ON & hard-locks DexNav Shiny -> ORAS (bit 9)
    push {r4, lr}
    bl   c_hook_collection_get_option_flags
    pop  {r4, pc}

.global Hook_OV140_AllocWork
.thumb_func
.align 2
Hook_OV140_AllocWork:
    @ Caller (OV 140 @ 0x0219D4CA): r0=proc, r1=origSize(0x3E8), r2=heapId(0x1C)
    push {r4, lr}
    bl   c_hook_ov140_alloc_work
    pop  {r4, pc}

.global Hook_OV140_AfterLoad
.thumb_func
.align 2
Hook_OV140_AfterLoad:
    @ Caller (OV 140 @ 0x0219DB72): r0=arg0, r7=OV140 work ptr
    push {r4, lr}
    movs r1, r7
    bl   c_hook_ov140_after_load
    pop  {r4, pc}

.global Hook_OV140_CommitVanilla
.thumb_func
.align 2
Hook_OV140_CommitVanilla:
    push {r4, lr}
    bl   c_hook_ov140_commit_vanilla
    pop  {r4, pc}

.global Hook_OV140_SaveOptions
.thumb_func
.align 2
Hook_OV140_SaveOptions:
    push {r4, lr}
    bl   c_hook_ov140_save_options
    pop  {r4, pc}

.global Hook_OV140_GetExtString
.thumb_func
.align 2
Hook_OV140_GetExtString:
    @ Callers (OV 140 @ 0x0219D2E6 & 0x0219D7AC): r0=extStringIdx
    push {r4, lr}
    bl   c_hook_ov140_get_ext_string
    pop  {r4, pc}

.global Hook_OV140_CreateWin
.thumb_func
.align 2
Hook_OV140_CreateWin:
    @ Caller (OV 140 @ 0x0219D7E2): r0..r3 & [sp+0..8]=GFL_BMPWIN_Create args, [sp+0x14]=winIdx, r5=dstPtr
    push {r0, r1}
    ldr  r0, [sp, #0x1c]
    cmp  r0, #0
    bne  1f
    ldr  r1, =s_ov140_tbl
    ldr  r1, [r1]
    movs r5, r1
1:
    ldr  r1, =s_ov140_color_btn_idx
    ldr  r1, [r1]
    cmp  r0, r1
    bne  2f
    movs r3, #12
2:
    ldr  r0, =0x020480C1
    mov  ip, r0
    pop  {r0, r1}
    bx   ip

.global Hook_OV140_Step
.thumb_func
.align 2
Hook_OV140_Step:
    @ Caller (OV 140 @ 0x0219E6E4): r0=scroll, r1=dir
    push {r4, lr}
    bl   c_hook_ov140_step
    pop  {r4, pc}

.global Hook_OV140_AfterCreateSprites
.thumb_func
.align 2
Hook_OV140_AfterCreateSprites:
    @ Caller (OV 140 @ 0x0219DA06): r0=cursorSpr, r1=6, r2=1, r7=work, r5=heap
    push {r4, lr}
    sub  sp, #8
    str  r5, [sp, #0]
    movs r3, r7
    bl   c_hook_ov140_after_create_sprites
    add  sp, #8
    pop  {r4, pc}

.global Hook_OV140_Scroll
.thumb_func
.align 2
Hook_OV140_Scroll:
    @ Callers (OV 140 @ 0x0219DD04, 0x0219E4B0, 0x0219E764): r0=subWork, r1=delta, r2=minY, r3=maxY
    push {r4, lr}
    bl   c_hook_ov140_scroll
    pop  {r4, pc}

.global Hook_OV140_SetBtnSpriteAnm
.thumb_func
.align 2
Hook_OV140_SetBtnSpriteAnm:
    @ Caller (OV 140 @ 0x0219D0D6): r0=spr, r1=anm, r4=subWork, r5=nextIdx(1..36), [sp+8]=highlightActive
    push {r6, lr}
    ldr  r6, [sp, #16]
    sub  sp, #8
    str  r6, [sp, #0]
    movs r2, r4
    movs r3, r5
    bl   c_hook_ov140_set_btn_sprite_anm
    add  sp, #8
    pop  {r6, pc}

.global Hook_OV140_TickSprites
.thumb_func
.align 2
Hook_OV140_TickSprites:
    @ Caller (OV 140 @ 0x0219EAF0): r6=work+0x1C4 (frameCounterPtr)
    push {r4, lr}
    movs r0, r6
    bl   c_hook_ov140_tick_sprites
    pop  {r4, pc}

.global Hook_OV140_FreeSprites
.thumb_func
.align 2
Hook_OV140_FreeSprites:
    @ Caller (OV 140 @ 0x0219E03E): r0=clactUnit
    push {r4, lr}
    bl   c_hook_ov140_free_sprites
    pop  {r4, pc}

.global Hook_OV140_FreeWins
.thumb_func
.align 2
Hook_OV140_FreeWins:
    @ Caller (OV 140 @ 0x0219E06A): r0=arg0
    push {r4, lr}
    bl   c_hook_ov140_free_wins
    pop  {r4, pc}

.global Hook_OW_FieldTick_Gate
.thumb_func
.align 2
Hook_OW_FieldTick_Gate:
    @ Caller (OV 36 @ 0x021815E6): r0, r1, r2
    push {r4, lr}
    bl   c_hook_ow_field_tick
    pop  {r4, pc}

.global Hook_OW_WildEncounter_Gate
.thumb_func
.align 2
Hook_OW_WildEncounter_Gate:
    @ Caller (OV 36 @ 0x021A18CA): r0..r3, [sp+0]=arg4, [sp+4]=arg5
    push {r4, r5, lr}
    ldr  r4, [sp, #12]
    ldr  r5, [sp, #16]
    sub  sp, #12
    str  r4, [sp, #0]
    str  r5, [sp, #4]
    bl   c_hook_ow_wild_encounter
    add  sp, #12
    pop  {r4, r5, pc}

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

.global Hook_BattleInfo_GaugeUpdate
.thumb_func
.align 2
Hook_BattleInfo_GaugeUpdate:
    @ Replaces Collection AL[6] @ 0x022331BC (called by OV 168 @ 0x021DF274 & FastForward @ 0x02232468)
    push {r4, lr}
    bl   c_hook_battle_info_gauge_update
    pop  {r4, pc}

.global Hook_BattleInfo_GaugeExit
.thumb_func
.align 2
Hook_BattleInfo_GaugeExit:
    @ Replaces Collection AL[6] @ 0x02233474 (called by OV 168 @ 0x021DF1C2)
    push {r4, lr}
    bl   c_hook_battle_info_gauge_exit
    pop  {r4, pc}

.global Hook_BattleInfo_DrawMoveTiles
.thumb_func
.align 2
Hook_BattleInfo_DrawMoveTiles:
    @ Replaces Collection AL[6] @ 0x022334B4 (called by OV 168 @ 0x021EAD84)
    push {r4, lr}
    bl   c_hook_battle_info_draw_move_tiles
    pop  {r4, pc}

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
    push {r4, lr}
    bl   c_hook_battle_info_start_target_select
    pop  {r4, pc}

.global Hook_BattleInfo_DrawTargetPanels
.thumb_func
.align 2
Hook_BattleInfo_DrawTargetPanels:
    @ Caller (OV 168 @ 0x021EAE44): r0=work, r1=task, r2=targetParam
    push {r4, lr}
    bl   c_hook_battle_info_draw_target_panels
    pop  {r4, pc}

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
    push {r4, lr}
    bl   c_hook_rtc_get_season
    pop  {r4, pc}

@ ============================================================================
@ Feature 6: Overworld Transient Actor (0xE000..0xEFFF) Save/Load Exclusion
@ ============================================================================

.global Hook_ActorSave_Save
.thumb_func
.align 2
Hook_ActorSave_Save:
    push {r4, lr}
    bl   c_hook_actor_save_save
    pop  {r4, pc}

.global Hook_ActorSave_Load
.thumb_func
.align 2
Hook_ActorSave_Load:
    push {r4, lr}
    bl   c_hook_actor_save_load
    pop  {r4, pc}

@ ============================================================================
@ Feature 7: 3-Difficulty Trainer Nature / IV / EV / Shiny Override (TR3D)
@ ============================================================================

.global Hook_TrainerParty_Difficulty
.thumb_func
.align 2
Hook_TrainerParty_Difficulty:
    @ Replaces AL[4] entry pointer at ARM9 0x020308C4 (r0=trainerId, r1=pokeParty, r2=heapId)
    push {r4, lr}
    bl   c_hook_trainer_party_difficulty
    pop  {r4, pc}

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

.global Hook_SaveControl_InitNewGame
.thumb_func
.align 2
Hook_SaveControl_InitNewGame:
    @ Replaces ARM9 @ 0x020074A8 tail pointer (r0=save->sv)
    push {r4, lr}
    bl   c_hook_save_init_new_game
    pop  {r4, pc}

.global Hook_SaveControl_Erase
.thumb_func
.align 2
Hook_SaveControl_Erase:
    @ Replaces ARM9 @ 0x020074B0 tail pointer (r0=SaveControl* save)
    push {r4, lr}
    bl   c_hook_save_erase
    pop  {r4, pc}

.global Hook_G3DActorSetAnimFrame_Zero
.thumb_func
.align 2
Hook_G3DActorSetAnimFrame_Zero:
    @ Caller (OV 36 @ 0x02183AE8): r0=actor, r1=idx, r2=framePtr (was NULL)
    push {r4, lr}
    bl   c_hook_g3d_set_anim_frame_zero
    pop  {r4, pc}

.global Hook_FindScriptActor_Self
.thumb_func
.align 2
Hook_FindScriptActor_Self:
    @ Caller (OV 36 @ 0x021A98E0): r0=FieldScriptEnv* env
    push {r4, lr}
    bl   c_hook_find_script_actor_self
    pop  {r4, pc}

@ ============================================================================
@ Feature 9-12: Quick Save, Quick Menu, UI Theme (B2/W2) & 8-Color Accent Theme
@ ============================================================================

.global Hook_EventSave_Update
.thumb_func
.align 2
Hook_EventSave_Update:
    @ Caller (OV 12 @ 0x0215C54E): r0=work, r1=state
    push {r4, lr}
    bl   c_hook_event_save_update
    pop  {r4, pc}

.global Hook_QuickMenu_LoadZoneSetSubscreen
.thumb_func
.align 2
Hook_QuickMenu_LoadZoneSetSubscreen:
    @ Caller (OV 35 @ 0x0217E85E): r0=gameData, r1=subscreenId(0)
    push {r4, lr}
    bl   c_hook_qm_load_zone_set_subscreen
    pop  {r4, pc}

.global Hook_QuickMenu_OnX_Grid
.thumb_func
.align 2
Hook_QuickMenu_OnX_Grid:
    @ Caller (OV 36 @ 0x021817F0): r0=gsys, r1=field, r2=heapId, [sp+8]=menuOpenedOut
    ldr  r3, [sp, #8]
    push {r4, lr}
    bl   c_hook_qm_on_x
    pop  {r4, pc}

.global Hook_QuickMenu_OnX_NoGrid
.thumb_func
.align 2
Hook_QuickMenu_OnX_NoGrid:
    @ Caller (OV 36 @ 0x02181C52): r0=gsys, r1=field, r2=heapId
    movs r3, #0
    push {r4, lr}
    bl   c_hook_qm_on_x
    pop  {r4, pc}

.global Hook_QuickMenu_CheckSubscreen
.thumb_func
.align 2
Hook_QuickMenu_CheckSubscreen:
    @ Callers (OV 36 @ 0x0218180C, 0x02181C78): r0=subscreen, r1=enabled, r5=gsys, r4=field
    push {r4, lr}
    movs r2, r5
    movs r3, r4
    bl   c_hook_qm_check_subscreen
    pop  {r4, pc}

.global Hook_QuickMenu_MenuCreated
.thumb_func
.align 2
Hook_QuickMenu_MenuCreated:
    @ Caller (OV 36 @ 0x0219FB3C): r0=0, r1=tmpHeapId, r4=menu
    push {r4, lr}
    movs r2, r4
    bl   c_hook_qm_menu_created
    pop  {r4, pc}

.global Hook_QuickMenu_MenuFree
.thumb_func
.align 2
Hook_QuickMenu_MenuFree:
    @ Caller (OV 36 @ 0x0219882A): r0=menu
    push {r4, lr}
    bl   c_hook_qm_menu_free
    pop  {r4, pc}

.global Hook_QuickMenu_MenuUpdate
.thumb_func
.align 2
Hook_QuickMenu_MenuUpdate:
    @ Caller (OV 36 @ 0x0219883C): r0=menu, r1=active
    push {r4, lr}
    bl   c_hook_qm_menu_update
    pop  {r4, pc}

.global Hook_QuickMenu_LoadBackdrop
.thumb_func
.align 2
Hook_QuickMenu_LoadBackdrop:
    @ Callers (OV 36 @ 0x0219FC9C, 0x0219FD0C): r0=subscreen, r1=tmpHeapId, r4=menu
    push {r4, lr}
    movs r2, r4
    bl   c_hook_qm_load_backdrop
    pop  {r4, pc}

.global Hook_QuickMenu_UpdateKeys
.thumb_func
.align 2
Hook_QuickMenu_UpdateKeys:
    @ Caller (OV 36 @ 0x0219FD14): r0=menu
    push {r4, lr}
    bl   c_hook_qm_update_keys
    pop  {r4, pc}

.global Hook_QuickMenu_UpdateTouch
.thumb_func
.align 2
Hook_QuickMenu_UpdateTouch:
    @ Caller (OV 36 @ 0x0219FD1A): r0=menu
    push {r4, lr}
    bl   c_hook_qm_update_touch
    pop  {r4, pc}

.global Hook_EventFieldMenu_Callback
.thumb_func
.align 2
Hook_EventFieldMenu_Callback:
    @ Replaces OV 12 @ 0x0215A838 callback ptr (r0=event, r1=state, r2=work)
    push {r4, lr}
    bl   c_hook_qm_event_callback
    pop  {r4, pc}

.global Hook_Arc_TrackCreate
.thumb_func
.align 2
Hook_Arc_TrackCreate:
    @ Caller (ARM9 @ 0x0204AA48): r0=arc, r1=arcId
    push {r4, lr}
    bl   c_hook_arc_track_create
    pop  {r4, pc}

.global Hook_Arc_TrackFree
.thumb_func
.align 2
Hook_Arc_TrackFree:
    @ Caller (ARM9 @ 0x0204AB16): r0=arc
    push {r4, lr}
    bl   c_hook_arc_track_free
    pop  {r4, pc}

.global Hook_NCLR_ReadById
.thumb_func
.align 2
Hook_NCLR_ReadById:
    @ Caller (ARM9 @ 0x0204B10A): r0=arcId, r1=fileId, r2=comp, r3=heapId
    push {r4, lr}
    bl   c_hook_nclr_read_by_id
    pop  {r4, pc}

.global Hook_NCLR_ReadByArc
.thumb_func
.align 2
Hook_NCLR_ReadByArc:
    @ Caller (ARM9 @ 0x0204B13E): r0=arc, r1=fileId, r2=comp, r3=heapId
    push {r4, lr}
    bl   c_hook_nclr_read_by_arc
    pop  {r4, pc}

.global Hook_NCLR_RecolorAndFlush
.thumb_func
.align 2
Hook_NCLR_RecolorAndFlush:
    @ Caller (ARM9 @ 0x0204B1BA): r0=pRawData, r1=size
    push {r4, lr}
    bl   c_hook_nclr_recolor_and_flush
    pop  {r4, pc}

.global Hook_ReadNCLR_ById
.thumb_func
.align 2
Hook_ReadNCLR_ById:
    @ Caller (ARM9 @ 0x0204B35C): r0=arcId, r1=fileId, r2=comp, r3=heapId
    push {r4, lr}
    bl   c_hook_g2dio_read_nclr_by_id
    pop  {r4, pc}

.global Hook_ReadNCLR_Arc
.thumb_func
.align 2
Hook_ReadNCLR_Arc:
    @ Entry hook (ARM9 @ 0x0204B37C): r0=arc, r1=fileId, r2=outPltt, r3=heapId
    push {r4, lr}
    bl   c_hook_g2dio_read_nclr_arc
    pop  {r4, pc}

.global Hook_Clact_LoadPlttData
.thumb_func
.align 2
Hook_Clact_LoadPlttData:
    @ Caller (ARM9 @ 0x0204BC0C): r0=arc, r1=fileId, r2=heapId, r3=arg3
    push {r4, lr}
    bl   c_hook_clact_load_pltt_data
    pop  {r4, pc}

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

.global Hook_UiTheme_IsWhite2
.thumb_func
.align 2
Hook_UiTheme_IsWhite2:
    push {r4, lr}
    bl   c_hook_ui_theme_is_white2
    pop  {r4, pc}

.global Hook_UiTheme_GetGameVersion
.thumb_func
.align 2
Hook_UiTheme_GetGameVersion:
    push {r4, lr}
    bl   c_hook_ui_theme_get_game_version
    pop  {r4, pc}

.global Hook_Accent_IsPink
.thumb_func
.align 2
Hook_Accent_IsPink:
    push {r4, lr}
    bl   c_hook_accent_is_pink
    pop  {r4, pc}

.global Hook_CGear_InitBaseGender
.thumb_func
.align 2
Hook_CGear_InitBaseGender:
    push {r4, lr}
    bl   c_hook_cgear_init_base_gender
    pop  {r4, pc}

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

.global Hook_MedalBox_GetRankPalette
.thumb_func
.align 2
Hook_MedalBox_GetRankPalette:
    push {r4, lr}
    bl   c_hook_medal_box_get_rank_palette
    pop  {r4, pc}

.global Hook_IntroG3d_NewScene
.thumb_func
.align 2
Hook_IntroG3d_NewScene:
    push {r4, lr}
    bl   c_hook_intro_g3d_new_scene
    pop  {r4, pc}

.global Hook_TC_InitRank
.thumb_func
.align 2
Hook_TC_InitRank:
    push {r4, lr}
    bl   c_hook_tc_init_rank
    pop  {r4, pc}

.global Hook_TC_LoadCardPalette
.thumb_func
.align 2
Hook_TC_LoadCardPalette:
    push {r4, lr}
    bl   c_hook_tc_load_card_palette
    pop  {r4, pc}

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

.global Hook_TC_LoadBackScreen
.thumb_func
.align 2
Hook_TC_LoadBackScreen:
    push {r4, lr}
    bl   c_hook_tc_load_back_screen
    pop  {r4, pc}

@ ============================================================================
@ Feature 9: In-Game Mega / Primal / Ultra / Gigantamax Pokédex Hooks (AL[4])
@ ============================================================================

.global Hook_Dex_GetFormCount
.thumb_func
.align 2
Hook_Dex_GetFormCount:
    push {r4, lr}
    bl   c_hook_dex_get_form_count
    pop  {r4, pc}

.global Hook_Dex_FormMsgId
.thumb_func
.align 2
Hook_Dex_FormMsgId:
    push {r4, lr}
    bl   c_hook_dex_form_msg_id
    pop  {r4, pc}

.global Hook_Dex_RegisterForm
.thumb_func
.align 2
Hook_Dex_RegisterForm:
    push {r4, lr}
    bl   c_hook_dex_register_form
    pop  {r4, pc}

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

.global Hook_Bag_MenuSort
.thumb_func
.align 2
Hook_Bag_MenuSort:
    @ Callers (OV 142 @ 0x0219CDEA, 0x0219CE06): r0=ItemMenuWork* work, r1=sortType
    push {r4, lr}
    bl   c_hook_bag_menu_sort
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
