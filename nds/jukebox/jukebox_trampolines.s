.syntax unified
.thumb
.section .text.jb_entry, "ax"

@ Hook @ ARM9 0x02005AD6 inside GFL_SoundBGMStack_Pop:
@ r5 = BGMStackEntry*, r0 = seq, r1 = 6 (LOAD_BANK|LOAD_WAVE), r2 = *heap.
@ If entry->waveLevel ([r5, #0x18]) != -1, waves were never unloaded -> skip reload.
.global JB_Hook_BGMPopReload
.thumb_func
.align 2
JB_Hook_BGMPopReload:
    ldr  r3, [r5, #0x18]
    adds r3, #1
    beq  1f
    ldr  r3, =0x02005AE5
    bx   r3
1:
    ldr  r3, =0x0206D2AD
    bx   r3

@ Hook @ ARM9 0x02005E7A inside GFL_SoundBGMFadeInEx:
@ Orig: push {r3, r4, r5, lr}; ... bl 0x0200602C
@ If Jukebox is active at top of stack and player volume is already 0x7F00 (not fading down),
@ skip the fade-from-0 dip by returning directly from GFL_SoundBGMFadeInEx.
.global JB_Hook_BGMFadeIn
.thumb_func
.align 2
JB_Hook_BGMFadeIn:
    push {r3, lr}
    bl   c_jb_should_skip_fadein
    cmp  r0, #0
    beq  1f
    add  sp, #8
    pop  {r3, r4, r5, pc}
1:
    pop  {r3, pc}

@ Hook @ ARM9 0x0203C0A8 (SPI flash save write):
@ Sets 90-frame audio cooldown to avoid SPI contention with streamed tracks,
@ then performs the original two instructions (ldr r1, =0x02141860; movs r0, #1).
.global JB_Hook_SaveStreamCooldown
.thumb_func
.align 2
JB_Hook_SaveStreamCooldown:
    ldr  r0, =g_jb_save_cooldown
    movs r1, #0x5A
    strb r1, [r0]
    ldr  r1, =0x02141860
    movs r0, #1
    bx   lr

@ ============================================================================
@ melonDS JIT Free Touch & VBlank-Safe GX DMA (hosted in AL[9] to keep AL[7] lean)
@ ============================================================================

.global Hook_GFL_HeapFree_JitTouch
.thumb_func
.align 2
Hook_GFL_HeapFree_JitTouch:
    @ Replaces AL[4] 0x02211AF4 GFL_HeapFree(ptr): touch every 16B line to invalidate melonDS JIT blocks
    push {r4, lr}
    movs r4, r0
    subs r0, #0x28
    ldr  r1, [r0]
    adds r1, r1, r4
    subs r1, #0x1C
    lsrs r2, r4, #4
    lsls r2, r2, #4
.L_jit_loop:
    ldrb r3, [r2, #1]
    strb r3, [r2, #1]
    adds r2, #16
    cmp  r2, r1
    blo  .L_jit_loop
    movs r0, r4
    bl   B2_GFL_HeapFree_FN
    pop  {r4, pc}

.global Hook_GX_BeginLoadTex
.thumb_func
.align 2
Hook_GX_BeginLoadTex:
    push {r4, r5, r6, lr}
    ldr  r5, .L_gx_disable_tex
    movs r6, #0x30
    b    .L_gx_begin_common

.global Hook_GX_BeginLoadTexPltt
.thumb_func
.align 2
Hook_GX_BeginLoadTexPltt:
    push {r4, r5, r6, lr}
    ldr  r5, .L_gx_disable_pltt
    movs r6, #0x28
.L_gx_begin_common:
    ldr  r4, .L_gx_state
    ldr  r0, [r4, r6]
    cmp  r0, #0
    bne  .L_gx_begin_already_locked
    ldr  r1, .L_reg_vcount
.L_gx_wait_vcount:
    ldrh r0, [r1]
    subs r0, #0xD5
    cmp  r0, #2
    bls  .L_gx_wait_vcount
.L_gx_begin_lock:
    bl   B2_OS_DisableScheduler_FN
    blx  r5
    cmp  r0, #0
    bne  .L_gx_begin_done
    bl   B2_OS_EnableScheduler_FN
    movs r0, #0
.L_gx_begin_done:
    pop  {r4, r5, r6, pc}
.L_gx_begin_already_locked:
    blx  r5
    pop  {r4, r5, r6, pc}

@ BGExtPltt loads target 2D PPU banks (VRAM_G / VRAM_H) with tiny DMAs: lock the OS
@ scheduler against OST/FS thread preemption while unmapped, with no 3D VCOUNT wait.
.global Hook_GX_BeginLoadBGExtPltt
.thumb_func
.align 2
Hook_GX_BeginLoadBGExtPltt:
    push {r4, r5, r6, lr}
    ldr  r5, .L_gx_disable_bg_ext
    movs r6, #0x14
    b    .L_gx_begin_novcount

.global Hook_GXS_BeginLoadBGExtPltt
.thumb_func
.align 2
Hook_GXS_BeginLoadBGExtPltt:
    push {r4, r5, r6, lr}
    ldr  r5, .L_gxs_disable_bg_ext
    movs r6, #0x08
.L_gx_begin_novcount:
    ldr  r4, .L_gx_state
    ldr  r0, [r4, r6]
    cmp  r0, #0
    bne  .L_gx_begin_already_locked
    b    .L_gx_begin_lock

.global Hook_GX_EndLoadTex
.thumb_func
.align 2
Hook_GX_EndLoadTex:
    push {r4, lr}
    movs r4, r0
    bl   B2_GX_SetBankForTex_FN
    b    .L_gx_end_common

.global Hook_GX_EndLoadTexPltt
.thumb_func
.align 2
Hook_GX_EndLoadTexPltt:
    push {r4, lr}
    movs r4, r0
    bl   B2_GX_SetBankForTexPltt_FN
    b    .L_gx_end_common

.global Hook_GX_EndLoadBGExtPltt
.thumb_func
.align 2
Hook_GX_EndLoadBGExtPltt:
    push {r4, lr}
    movs r4, r0
    bl   B2_GX_SetBankForBGExtPltt_FN
    b    .L_gx_end_common

.global Hook_GXS_EndLoadBGExtPltt
.thumb_func
.align 2
Hook_GXS_EndLoadBGExtPltt:
    push {r4, lr}
    movs r4, r0
    bl   B2_GX_SetBankForSubBGExtPltt_FN
.L_gx_end_common:
    cmp  r4, #0
    beq  .L_gx_end_done
    bl   B2_OS_EnableScheduler_FN
    bl   B2_OS_RescheduleThread_FN
.L_gx_end_done:
    pop  {r4, pc}

.global Hook_GX_LoadTex
.thumb_func
.align 2
Hook_GX_LoadTex:
    @ Replaces 0x02076172 (`sub sp, #0xC; adds r3, r1, #0`) inside GX_LoadTex(src, dest, sz)
    mov  r7, lr
.L_gx_load_loop:
    ldr  r4, .L_gx_state
    ldr  r4, [r4, #0x30]
    cmp  r4, #0
    beq  .L_gx_load_orig
    ldr  r4, .L_reg_vcount
    ldrh r4, [r4]
    movs r5, r0
    movs r6, r1
    movs r3, #0xD7
    subs r3, r3, r4
    bmi  .L_gx_load_orig
    beq  .L_gx_load_yield
    subs r3, #1
    lsls r3, r3, #11            @ ~2 KB per scanline budget before line 215
    cmp  r2, r3
    bls  .L_gx_load_orig
    movs r4, #1
    lsls r4, r4, #12            @ reserve 4 KB margin
    subs r3, r3, r4
    ble  .L_gx_load_yield
    push {r2, r3}
    movs r2, r3
    bl   B2_GX_LoadTex_FN
    pop  {r2, r3}
    adds r5, r5, r3
    adds r6, r6, r3
    subs r2, r2, r3
.L_gx_load_yield:
    push {r2, r7}
    bl   B2_GX_EndLoadTex_FN
    ldr  r4, .L_reg_vcount
.L_gx_wait_vblank_end:
    ldrh r0, [r4]
    cmp  r0, #0xC0
    blo  .L_gx_wait_vblank_done
    cmp  r0, #0xD7
    bls  .L_gx_wait_vblank_end
.L_gx_wait_vblank_done:
    bl   B2_GX_BeginLoadTex_FN
    pop  {r2, r7}
    movs r0, r5
    movs r1, r6
    b    .L_gx_load_loop
.L_gx_load_orig:
    sub  sp, #0x0C
    adds r3, r1, #0
    bx   r7
.align 2
.L_reg_vcount:          .word 0x04000006
.L_gx_state:            .word 0x0214C050
.L_gx_disable_tex:      .word 0x02076CA1
.L_gx_disable_pltt:     .word 0x02076CB1
.L_gx_disable_bg_ext:   .word 0x02076C61
.L_gxs_disable_bg_ext:  .word 0x02076C81
