/* Redux owns only the last 1536 bytes of the existing zero-filled payload slot. */
ENTRY(ReduxAbility_Pinch)
/* Overlay BL/entry sites reference these by address; keep them through LTO. */
EXTERN(ReduxAbility_Pinch)
EXTERN(ReduxAbility_Trapping)
EXTERN(ReduxAbility_Harvest)
EXTERN(ReduxAbility_HeatproofEvents)
EXTERN(ReduxAbility_RivalryEvents)
EXTERN(ReduxAbility_TruantEvents)
EXTERN(ReduxAbility_HeavyMetalEvents)
EXTERN(ReduxAbility_LightMetalEvents)
EXTERN(ReduxAbility_PickupEvents)
SECTIONS {
    . = 0x0223ED80;
    .text : { *(.text*) }
    .rodata : ALIGN(4) { *(.rodata*) }
    .data : ALIGN(4) { *(.data*) }
    .bss (NOLOAD) : { *(.bss*) *(COMMON) }
    ASSERT(SIZEOF(.data) == 0, "Redux ability rules must not have mutable initialized state")
    ASSERT(SIZEOF(.bss) == 0, "Redux ability rules must use native per-ability work")
    ASSERT(. <= 0x0223F380, "Redux ability rules exceed their reserved slot")
    /DISCARD/ : { *(.ARM.attributes) *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) }
}
