INCLUDE nds/include/bw2_thumb.ld
ENTRY(Hook_OV140_AllocWork)
SECTIONS {
    . = 0x0219F314;
    .text : {
        KEEP(*(.text.ov140_entry))
        *(.text*)
    }
    .rodata : ALIGN(4) {
        *(.rodata*)
    }
    .data : ALIGN(4) {
        *(.data*)
    }
    . = ALIGN(4);
    __ov140_ext_data_end = .;
    .bss (NOLOAD) : ALIGN(4) {
        __ov140_ext_bss_start = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        __ov140_ext_bss_end = .;
    }
    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}
