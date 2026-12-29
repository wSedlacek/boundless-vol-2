# Boundless Black 2 Vol. I — NDS ARM9 & Overlay C/ASM Payload Rules
# Included from the root Makefile.

NDS_BUILD  := build/nds
NDS_CCACHE := $(if $(filter 1,$(NO_CCACHE)),,$(shell command -v ccache 2>/dev/null))
ifneq ($(NDS_CCACHE),)
NDS_CCACHE_ENV := CCACHE_DIR="$(or $(BW2_CACHE_DIR),$(HOME)/.cache/pokemon-unwritten)/ccache" CCACHE_BASEDIR="$(CURDIR)" CCACHE_NOHASHDIR=1
NDS_CC := $(NDS_CCACHE_ENV) $(NDS_CCACHE) $(ARM_CC)
else
NDS_CC := $(ARM_CC)
endif
NDS_ARCH   := -target armv5te-none-eabi -mthumb -march=armv5te
NDS_CFLAGS := $(NDS_ARCH) -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra -Werror -Inds/include -Ishared
NDS_OPT    := -Os

vpath %.c nds/payload nds/overlays nds/jukebox shared
vpath %.s nds/payload nds/overlays nds/jukebox

-include $(LOCAL_FEATURES_MK)

ifeq ($(LOCAL_3D_BGS),1)
EXTRA_PAYLOAD_OBJS += $(NDS_BUILD)/battle_bg_3d_nds.o
$(NDS_BUILD)/battle_bg_3d_nds.o: $(LOCAL_BG_DIR)/battle_bg_3d_nds.c force-payload-link
	@mkdir -p $(@D)
	$(NDS_CC) $(NDS_CFLAGS) $(NDS_OPT) -MMD -MP -c $< -o $@
endif

nds_objs = $(patsubst %,$(NDS_BUILD)/%.o,$(1))

# Link order is part of the ROM layout.
PAYLOAD_OBJS := $(EXTRA_PAYLOAD_OBJS) $(call nds_objs,trampolines battle_scan party_rename difficulty_rules \
	overworld_qol quick_save bag_autosort ui_themes mega_pokedex stability_fixes battle_ai_policy battle_ai \
	battle_info capture_swap bw1_trainers item_restore hm_field gym_fields trainer_rematch)
UNWRITTEN_ABILITY_OBJS := $(call nds_objs,unwritten_abilities unwritten_abilities_native)

$(PAYLOAD_OBJS) $(UNWRITTEN_ABILITY_OBJS): NDS_OPT := -Oz -flto

$(NDS_BUILD)/%.o: %.c
	@mkdir -p $(@D)
	$(NDS_CC) $(NDS_CFLAGS) $(NDS_OPT) -MMD -MP -c $< -o $@

$(NDS_BUILD)/%.o: %.s
	@mkdir -p $(@D)
	$(ARM_CC) $(NDS_ARCH) -c $< -o $@

-include $(wildcard $(NDS_BUILD)/*.d)

# $(call nds_link,name,linker script,objects,extra linker flags)
define nds_link
$(NDS_BUILD)/$(1).elf: $(3) $(2) nds/include/bw2_thumb.ld
	$$(ARM_LD) --fatal-warnings $(4) -T $(2) $(3) -o $$@
endef

$(eval $(call nds_link,payload,nds/payload/linker.ld,$(PAYLOAD_OBJS)))
$(eval $(call nds_link,ov140_ext,nds/overlays/ov140_linker.ld,$(call nds_objs,ov140_trampolines ov140_options)))
$(eval $(call nds_link,pokedex_ext,nds/overlays/pokedex_linker.ld,$(call nds_objs,pokedex_trampolines pokedex_strategy)))
$(eval $(call nds_link,dexnav_app,nds/overlays/dexnav_app.ld,$(call nds_objs,dexnav_app),-e dxnv_init))
$(eval $(call nds_link,dexnav_panel,nds/overlays/dexnav_panel.ld,$(call nds_objs,dexnav_panel),-e dxnp_init))
$(eval $(call nds_link,jukebox_engine,nds/jukebox/jukebox_linker.ld,$(call nds_objs,jukebox_trampolines jukebox_engine)))
$(eval $(call nds_link,unwritten_abilities,nds/overlays/unwritten_abilities.ld,$(UNWRITTEN_ABILITY_OBJS)))

$(NDS_BUILD)/%.bin: $(NDS_BUILD)/%.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

.PHONY: force-payload-link payload unwritten-abilities
force-payload-link:

# Always relinked: the marker records which local extension this payload was built for.
$(NDS_BUILD)/payload.elf: force-payload-link

$(NDS_BUILD)/payload.bin: $(NDS_BUILD)/payload.elf
	@printf %s "$$BOUNDLESS_LOCAL_EXTENSION" > $(NDS_BUILD)/payload-extension.txt
	$(ARM_OBJCOPY) -O binary --only-section=.ai_vm $< $(NDS_BUILD)/ai_vm.bin
	$(ARM_OBJCOPY) -O binary --remove-section=.ai_vm $< $@
	@ls -lh $@

payload: $(patsubst %,$(NDS_BUILD)/%.bin,payload ov140_ext pokedex_ext dexnav_app dexnav_panel jukebox_engine)
unwritten-abilities: $(NDS_BUILD)/unwritten_abilities.bin
