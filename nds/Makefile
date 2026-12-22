# Boundless Black 2 Vol. I — NDS ARM9 & Overlay C/ASM Payload Rules
# Included from the root Makefile.

NDS_BUILD := build/nds
NDS_CFLAGS := -target armv5te-none-eabi -mthumb -march=armv5te -Os -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra -Inds/include -Ishared
NDS_PAYLOAD_CFLAGS := -target armv5te-none-eabi -mthumb -march=armv5te -Oz -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra -flto -Inds/include -Ishared

-include $(LOCAL_FEATURES_MK)

PAYLOAD_OBJS := $(EXTRA_PAYLOAD_OBJS) \
	$(NDS_BUILD)/trampolines.o \
	$(NDS_BUILD)/battle_scan.o \
	$(NDS_BUILD)/party_rename.o \
	$(NDS_BUILD)/difficulty_rules.o \
	$(NDS_BUILD)/overworld_qol.o \
	$(NDS_BUILD)/quick_save.o \
	$(NDS_BUILD)/bag_autosort.o \
	$(NDS_BUILD)/ui_themes.o \
	$(NDS_BUILD)/mega_pokedex.o \
	$(NDS_BUILD)/stability_fixes.o \
	$(NDS_BUILD)/battle_ai_policy.o \
	$(NDS_BUILD)/battle_ai.o \
	$(NDS_BUILD)/battle_info.o \
	$(NDS_BUILD)/capture_swap.o \
	$(NDS_BUILD)/bw1_trainers.o \
	$(NDS_BUILD)/item_restore.o

$(NDS_BUILD)/battle_scan.o $(NDS_BUILD)/party_rename.o \
$(NDS_BUILD)/quick_save.o $(NDS_BUILD)/bag_autosort.o $(NDS_BUILD)/ui_themes.o $(NDS_BUILD)/stability_fixes.o $(NDS_BUILD)/battle_info.o \
$(NDS_BUILD)/bw1_trainers.o $(NDS_BUILD)/item_restore.o: $(NDS_BUILD)/%.o: nds/payload/%.c nds/include/bw2_addrs.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/difficulty_rules.o: nds/payload/difficulty_rules.c nds/include/bw2_addrs.h shared/difficulty_picker.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/capture_swap.o: nds/payload/capture_swap.c nds/include/bw2_addrs.h shared/jukebox_catalog.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/overworld_qol.o: nds/payload/overworld_qol.c nds/include/bw2_addrs.h nds/include/ow_temperament.h shared/ow_interact.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/mega_pokedex.o: nds/payload/mega_pokedex.c nds/include/bw2_addrs.h nds/include/mega_dex_table.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/battle_ai_policy.o: shared/battle_ai_policy.c shared/battle_ai_policy.h shared/battle_ai_strategy.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/battle_ai.o: nds/payload/battle_ai.c shared/battle_ai_policy.h shared/battle_ai_strategy.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/trampolines.o: nds/payload/trampolines.s
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

.PHONY: force-payload-link payload vol2-abilities
force-payload-link:

$(NDS_BUILD)/payload.elf: $(PAYLOAD_OBJS) nds/payload/linker.ld nds/include/bw2_thumb.ld force-payload-link
	$(ARM_LD) -T nds/payload/linker.ld $(PAYLOAD_OBJS) -o $@
	@python3 -c 'import os,pathlib; pathlib.Path("$(NDS_BUILD)/payload-extension.txt").write_text(os.environ.get("BOUNDLESS_LOCAL_EXTENSION", ""))'

$(NDS_BUILD)/payload.bin: $(NDS_BUILD)/payload.elf
	$(ARM_OBJCOPY) -O binary --only-section=.ai_vm $< $(NDS_BUILD)/ai_vm.bin
	$(ARM_OBJCOPY) -O binary --remove-section=.ai_vm $< $@
	@ls -lh $@

$(NDS_BUILD)/ov140_trampolines.o: nds/overlays/ov140_trampolines.s
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

$(NDS_BUILD)/ov140_options.o: nds/overlays/ov140_options.c nds/include/bw2_addrs.h shared/jukebox_catalog.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_CFLAGS) -c $< -o $@

$(NDS_BUILD)/ov140_ext.elf: $(NDS_BUILD)/ov140_trampolines.o $(NDS_BUILD)/ov140_options.o nds/overlays/ov140_linker.ld nds/include/bw2_thumb.ld
	$(ARM_LD) -T nds/overlays/ov140_linker.ld $(NDS_BUILD)/ov140_trampolines.o $(NDS_BUILD)/ov140_options.o -o $@

$(NDS_BUILD)/ov140_ext.bin: $(NDS_BUILD)/ov140_ext.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

$(NDS_BUILD)/pokedex_trampolines.o: nds/overlays/pokedex_trampolines.s
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

$(NDS_BUILD)/pokedex_strategy.o: nds/overlays/pokedex_strategy.c
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_CFLAGS) -c $< -o $@

$(NDS_BUILD)/pokedex_ext.elf: $(NDS_BUILD)/pokedex_trampolines.o $(NDS_BUILD)/pokedex_strategy.o nds/overlays/pokedex_linker.ld
	$(ARM_LD) -T nds/overlays/pokedex_linker.ld $(NDS_BUILD)/pokedex_trampolines.o $(NDS_BUILD)/pokedex_strategy.o -o $@

$(NDS_BUILD)/pokedex_ext.bin: $(NDS_BUILD)/pokedex_ext.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

$(NDS_BUILD)/dexnav_app.o: nds/overlays/dexnav_app.c nds/include/dexnav_common.h nds/include/dexnav_egg_table.h nds/include/mega_dex_table.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_CFLAGS) -c $< -o $@

$(NDS_BUILD)/dexnav_app.elf: $(NDS_BUILD)/dexnav_app.o nds/overlays/dexnav_app.ld
	$(ARM_LD) -e dxnv_init -T nds/overlays/dexnav_app.ld $(NDS_BUILD)/dexnav_app.o -o $@

$(NDS_BUILD)/dexnav_app.bin: $(NDS_BUILD)/dexnav_app.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

$(NDS_BUILD)/dexnav_panel.o: nds/overlays/dexnav_panel.c nds/include/dexnav_common.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_CFLAGS) -c $< -o $@

$(NDS_BUILD)/dexnav_panel.elf: $(NDS_BUILD)/dexnav_panel.o nds/overlays/dexnav_panel.ld
	$(ARM_LD) -e dxnp_init -T nds/overlays/dexnav_panel.ld $(NDS_BUILD)/dexnav_panel.o -o $@

$(NDS_BUILD)/dexnav_panel.bin: $(NDS_BUILD)/dexnav_panel.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

$(NDS_BUILD)/jukebox_trampolines.o: nds/jukebox/jukebox_trampolines.s
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

$(NDS_BUILD)/jukebox_engine.o: nds/jukebox/jukebox_engine.c shared/jukebox_catalog.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_CFLAGS) -c $< -o $@

$(NDS_BUILD)/jukebox_engine.elf: $(NDS_BUILD)/jukebox_trampolines.o $(NDS_BUILD)/jukebox_engine.o nds/jukebox/jukebox_linker.ld
	$(ARM_LD) -T nds/jukebox/jukebox_linker.ld $(NDS_BUILD)/jukebox_trampolines.o $(NDS_BUILD)/jukebox_engine.o -o $@

$(NDS_BUILD)/jukebox_engine.bin: $(NDS_BUILD)/jukebox_engine.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

payload: $(NDS_BUILD)/payload.bin $(NDS_BUILD)/ov140_ext.bin $(NDS_BUILD)/pokedex_ext.bin $(NDS_BUILD)/dexnav_app.bin $(NDS_BUILD)/dexnav_panel.bin $(NDS_BUILD)/jukebox_engine.bin

$(NDS_BUILD)/vol2_abilities.o: nds/overlays/vol2_abilities.c nds/overlays/vol2_abilities.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/vol2_abilities_native.o: nds/overlays/vol2_abilities_native.c nds/overlays/vol2_abilities.h
	@mkdir -p $(NDS_BUILD)
	$(ARM_CC) $(NDS_PAYLOAD_CFLAGS) -c $< -o $@

$(NDS_BUILD)/vol2_abilities.elf: $(NDS_BUILD)/vol2_abilities.o $(NDS_BUILD)/vol2_abilities_native.o nds/overlays/vol2_abilities.ld
	$(ARM_LD) -T nds/overlays/vol2_abilities.ld $(NDS_BUILD)/vol2_abilities.o $(NDS_BUILD)/vol2_abilities_native.o -o $@

$(NDS_BUILD)/vol2_abilities.bin: $(NDS_BUILD)/vol2_abilities.elf
	$(ARM_OBJCOPY) -O binary $< $@

vol2-abilities: $(NDS_BUILD)/vol2_abilities.bin
