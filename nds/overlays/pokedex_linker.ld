ENTRY(Hook_Dex_DefaultHabitat)
SECTIONS {
    . = 0x021AE5E0;
    .text : {
        KEEP(*(.text.dex_entry))
        *(.text*)
    }
    .rodata : ALIGN(4) {
        *(.rodata*)
    }
    .data : ALIGN(4) {
        *(.data*)
    }
    . = ALIGN(4);
    __dex_ext_data_end = .;
    .bss (NOLOAD) : ALIGN(4) {
        __dex_ext_bss_start = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        __dex_ext_bss_end = .;
    }
    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}
