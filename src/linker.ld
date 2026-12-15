SECTIONS {
    . = 0x02236480;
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
    .bss 0x02236200 (NOLOAD) : {
        *(.bss*)
        *(COMMON)
    }
    ASSERT(. <= 0x02236400, "Payload .bss overflow into AI reveal state / AL[7]")
    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}
