.syntax unified
.thumb
.section .text.ov140_entry, "ax"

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
