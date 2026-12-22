ENTRY(JB_Hook_BGMPopReload)

MEMORY {
    JUKEBOX_RAM (rwx) : ORIGIN = 0x02243000, LENGTH = 0x0700
}

SECTIONS {
    .text : {
        KEEP(*(.text.jb_entry))
        *(.text*)
        *(.rodata*)
    } > JUKEBOX_RAM

    .data : ALIGN(4) {
        *(.data*)
    } > JUKEBOX_RAM

    . = ALIGN(4);
    __jb_data_end = .;

    .bss (NOLOAD) : ALIGN(4) {
        __jb_bss_start = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        ASSERT(. <= 0x022436FC, "Jukebox AL[9] overflowed reserved zone-BGM slot 0x022436FC");
        . = 0x02243700;
        __jb_bss_end = .;
    } > JUKEBOX_RAM

    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}

B2_GFL_HeapFree_FN         = 0x0203A24D;
B2_GX_BeginLoadTex_FN      = 0x02076139;
B2_GX_LoadTex_FN           = 0x02076171;
B2_GX_EndLoadTex_FN        = 0x02076279;
B2_GX_SetBankForBGExtPltt_FN    = 0x02076759;
B2_GX_SetBankForSubBGExtPltt_FN = 0x020767F5;
B2_GX_SetBankForTex_FN          = 0x02076861;
B2_GX_SetBankForTexPltt_FN      = 0x0207695D;
B2_OS_RescheduleThread_FN  = 0x0207A919;
B2_OS_DisableScheduler_FN  = 0x0207AAB5;
B2_OS_EnableScheduler_FN   = 0x0207AAD9;
