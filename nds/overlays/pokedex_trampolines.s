.syntax unified
.thumb
.section .text.dex_entry, "ax", %progbits

@ ============================================================================
@ OV 302 Extension Trampolines @ 0x021AE5E0 (0 bytes permanent Main RAM!)
@ All trampolines push {r4, lr} (8 bytes) to preserve AAPCS 8-byte SP alignment
@ across every C entry point without clobbering r0..r3 arguments.
@ ============================================================================

.global Hook_Dex_DefaultHabitat
.thumb_func
.align 2
Hook_Dex_DefaultHabitat:
    @ Caller (OV 302 @ 0x021ACF1C): r0=zukanSave, r1=listOut, r2=heapId
    push {r4, lr}
    bl   c_hook_dex_default_habitat
    pop  {r4, pc}

.global Hook_DexDetail_StartTab
.thumb_func
.align 2
Hook_DexDetail_StartTab:
    @ Caller (OV 298 @ 0x021A04AC, 0x021A0562): r0=param, r1=detailWork
    push {r4, lr}
    bl   c_hook_dex_detail_start_tab
    pop  {r4, pc}

.global Hook_DexDetail_OnButton
.thumb_func
.align 2
Hook_DexDetail_OnButton:
    @ Caller (OV 298 @ 0x021A058E): r0=tabMgr, r1=commonWork, r2=btnRet, r4=detailWork
    push {r4, lr}
    adds r3, r4, #0
    bl   c_hook_dex_detail_on_button
    pop  {r4, pc}

.global Hook_DexNav_CreateButtons
.thumb_func
.align 2
Hook_DexNav_CreateButtons:
    @ Caller (OV 298 @ 0x021A1886): r0=initStruct, r1=heapId
    push {r4, lr}
    bl   c_hook_dex_nav_create_buttons
    pop  {r4, pc}

.global Hook_DexNav_KeyInput
.thumb_func
.align 2
Hook_DexNav_KeyInput:
    @ Caller (OV 298 @ 0x021A1434): r0=navBar
    push {r4, lr}
    bl   c_hook_dex_nav_key_input
    pop  {r4, pc}

.global Hook_DexNav_TabToBtn
.thumb_func
.align 2
Hook_DexNav_TabToBtn:
    @ Caller (OV 298 @ 0x021A1930): r0=tabIdx -> r0=btnIdx
    push {r4, lr}
    bl   c_hook_dex_nav_tab_to_btn
    pop  {r4, pc}

.global Hook_DexNav_StartPulse
.thumb_func
.align 2
Hook_DexNav_StartPulse:
    @ Caller (OV 298 @ 0x021A1952): r0=navBar
    push {r4, lr}
    bl   c_hook_dex_nav_start_pulse
    pop  {r4, pc}

.global Hook_DexNav_StopPulse
.thumb_func
.align 2
Hook_DexNav_StopPulse:
    @ Caller (OV 298 @ 0x021A199A): r0=navBar
    push {r4, lr}
    bl   c_hook_dex_nav_stop_pulse
    pop  {r4, pc}

.global Hook_DexNav_InfoInit
.thumb_func
.align 2
Hook_DexNav_InfoInit:
    @ Caller (OV 298 @ 0x021A26DA): r0=navBar, r1=mode, r2=tabIdx, r3=hasPrevNext
    push {r4, lr}
    bl   c_hook_dex_nav_info_init
    pop  {r4, pc}

.global Hook_DexNav_InfoSetTab
.thumb_func
.align 2
Hook_DexNav_InfoSetTab:
    @ Caller (OV 298 @ 0x021A26EC): r0=navBar, r1=tabIdx (0 -> remapped to 4 when MOVES tab)
    push {r4, lr}
    bl   c_hook_dex_nav_info_set_tab
    pop  {r4, pc}

.global Hook_DexNav_SetTab
.thumb_func
.align 2
Hook_DexNav_SetTab:
    @ Callers (OV 298 @ 0x021A36D6, 0x021A6752, 0x021A7E02): r0=navBar, r1=tabIdx
    push {r4, lr}
    bl   c_hook_dex_nav_set_tab
    pop  {r4, pc}

.global Hook_DexInfo_Init
.thumb_func
.align 2
Hook_DexInfo_Init:
    @ Caller (OV 298 @ 0x021A2856): r0=commonWork, r1=tabWork, r2=param
    push {r4, lr}
    bl   c_hook_dex_info_init
    pop  {r4, pc}

.global Hook_DexInfo_OnMonChange
.thumb_func
.align 2
Hook_DexInfo_OnMonChange:
    @ Caller (OV 298 @ 0x021A2A28): r0=commonWork, r1=tabWork, r2=param
    push {r4, lr}
    bl   c_hook_dex_info_mon_change
    pop  {r4, pc}

.global Hook_DexInfo_Touch
.thumb_func
.align 2
Hook_DexInfo_Touch:
    @ Caller (OV 298 @ 0x021A28E4): r0=commonWork, r1=tabWork, r2=param
    push {r4, lr}
    bl   c_hook_dex_info_touch
    pop  {r4, pc}

.global Hook_DexInfo_Keys
.thumb_func
.align 2
Hook_DexInfo_Keys:
    @ Caller (OV 298 @ 0x021A28F2): r0=commonWork, r1=tabWork, r2=param
    push {r4, lr}
    bl   c_hook_dex_info_keys
    pop  {r4, pc}

.global Hook_DexInfo_StartOut
.thumb_func
.align 2
Hook_DexInfo_StartOut:
    @ OV298 0x021A28AE: r0 = MAIN blend (tabWork+0x0C), r4 = tabWork
    ldr  r1, [r4, #0x14]   @ 1 = switch tab, 2 = leave detail
    push {r4, lr}
    bl   c_hook_dex_info_start_out
    pop  {r4, pc}

.global Hook_DexInfo_BlendUpdate
.thumb_func
.align 2
Hook_DexInfo_BlendUpdate:
    @ OV298 0x021A296C: r0 = MAIN blend, r1 = SUB blend (end of Info/Moves Main)
    push {r4, lr}
    adds r4, r0, #0
    ldr  r2, =0x0219FDED   @ PokedexDetailBlend_Update (Thumb)
    blx  r2
    adds r0, r4, #0
    bl   c_hook_dex_info_sync_icons
    pop  {r4, pc}
.ltorg

.global Hook_DexInfo_End
.thumb_func
.align 2
Hook_DexInfo_End:
    @ Caller (OV 298 @ 0x021A2588): r0=commonWork, r1=tabWork, r2=param
    push {r4, lr}
    bl   c_hook_dex_info_end
    pop  {r4, pc}

.global Hook_Dex_ParamGetSpecies
.thumb_func
.align 2
Hook_Dex_ParamGetSpecies:
    @ Veneer target from OV 298 @ 0x0219FD40: r0=param -> r0=species
    push {r4, lr}
    bl   c_hook_dex_param_get_species
    pop  {r4, pc}

.global Hook_Dex_GetDisplayInfo
.thumb_func
.align 2
Hook_Dex_GetDisplayInfo:
    @ Callers (OV 298 INFO/AREA/CRY/FORMS): r0=zukan, r1=sp, r2=&sex, r3=&rare, [sp]=&form, [sp+4]=heapId
    @ Push {r4, lr} (8B) + sub sp, #8 (8B) = 16B total -> preserves 8-byte AAPCS stack alignment!
    push {r4, lr}
    sub  sp, #8
    ldr  r4, [sp, #16]
    str  r4, [sp, #0]
    ldr  r4, [sp, #20]
    str  r4, [sp, #4]
    bl   c_hook_dex_get_display_info
    add  sp, #8
    pop  {r4, pc}

