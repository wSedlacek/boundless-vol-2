/* Vol. II owns only the last 1024 bytes of the existing zero-filled payload slot. */
ENTRY(Vol2Ability_Pinch)
/* Overlay BL/entry sites reference these by address; keep them through LTO. */
EXTERN(Vol2Ability_Pinch)
EXTERN(Vol2Ability_Trapping)
EXTERN(Vol2Ability_Harvest)
EXTERN(Vol2Ability_HeatproofEvents)
EXTERN(Vol2Ability_RivalryEvents)
EXTERN(Vol2Ability_TruantEvents)
EXTERN(Vol2Ability_HeavyMetalEvents)
EXTERN(Vol2Ability_LightMetalEvents)
EXTERN(Vol2Ability_PickupEvents)
SECTIONS {
    . = 0x0223F580;
    .text : { *(.text*) }
    .rodata : ALIGN(4) { *(.rodata*) }
    .data : ALIGN(4) { *(.data*) }
    .bss (NOLOAD) : { *(.bss*) *(COMMON) }
    ASSERT(SIZEOF(.data) == 0, "Vol. II ability rules must not have mutable initialized state")
    ASSERT(SIZEOF(.bss) == 0, "Vol. II ability rules must use native per-ability work")
    ASSERT(. <= 0x0223F980, "Vol. II ability rules exceed their reserved slot")
    /DISCARD/ : { *(.ARM.attributes) *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) }
}
