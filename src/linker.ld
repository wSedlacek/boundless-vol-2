ENTRY(Hook_BattleScan_GetClientID)
SECTIONS {
    . = 0x02236780;
    .text : {
        KEEP(*(.text.entry))
        KEEP(*(.text.ai_entry))
        *(.text*)
    }
    .rodata : ALIGN(4) {
        *(.rodata*)
    }
    .data : ALIGN(4) {
        *(.data*)
    }
    .bss 0x02236500 (NOLOAD) : {
        *(.bss*)
        *(COMMON)
    }
    ASSERT(. <= 0x02236780, "Payload .bss overflow into AL[7]")
    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}
