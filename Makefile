# boundless-vol-2 — Unified NDS Vol. I + Vol. II, Native New 3DS Port & Strategy Guide
# `make` lists the documented targets (the `##` comments below).
SHELL := /bin/zsh
.DEFAULT_GOAL := help
.NOTPARALLEL:

MAIN_REPO := $(shell d=$$(git rev-parse --git-common-dir 2>/dev/null); if [ "$$d" = ".git" ]; then pwd; elif [ -n "$$d" ]; then dirname "$$d"; fi)
export PYTHONPYCACHEPREFIX ?= $(or $(BW2_CACHE_DIR),$(HOME)/.cache/boundless-vol-2)/pycache
BASE_PYTHON = $(shell if command -v proto >/dev/null 2>&1 && p=$$(proto -r text bin python 2>/dev/null) && [ -x "$$p" ]; then echo "$$p"; elif [ -x "$(HOME)/.proto/shims/python" ]; then echo "$(HOME)/.proto/shims/python"; else echo python3; fi)
PYTHON  ?= $(shell if [ -x .venv/bin/python3 ]; then echo .venv/bin/python3; elif [ -n "$(MAIN_REPO)" ] && [ -x "$(MAIN_REPO)/.venv/bin/python3" ]; then echo "$(MAIN_REPO)/.venv/bin/python3"; elif [ -x "$(HOME)/.proto/shims/python" ]; then echo "$(HOME)/.proto/shims/python"; else echo python3; fi)
XDELTA3 ?= xdelta3
ARM_CC  ?= $(shell [ -x /usr/bin/clang ] && echo /usr/bin/clang || echo clang)
LLVM_SEARCH := $(shell for d in "" "$(HOME)/.swiftly/bin/" "/opt/homebrew/opt/llvm/bin/" "/usr/local/opt/llvm/bin/" "$(HOME)/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin/"; do \
	if "$${d}ld.lld" --version >/dev/null 2>&1; then echo "$$d"; break; fi; done)
ARM_LD      ?= $(LLVM_SEARCH)ld.lld
ARM_OBJCOPY ?= $(LLVM_SEARCH)llvm-objcopy
LLVM_NM     ?= $(LLVM_SEARCH)llvm-nm

export LLVM_NM
export PYTHONPATH := .:tools/port

# Evaluated only by the targets that use them.
BLACK2_ROM ?= $(shell $(PYTHON) tools/workspace.py black2)
BB2_ROM    ?= $(shell $(PYTHON) tools/workspace.py boundless-black2)
BB2_PATCH  := patches/nds/upstream/boundless-black-2-v1.1.0.xdelta

# LOCAL_3D_BGS=1: local builds with the untracked patches/local/ 3D battle backgrounds.
LOCAL_3D_BGS ?= 0
ifeq ($(LOCAL_3D_BGS),1)
LOCAL_BG_DIR := $(if $(wildcard patches/local/battle_bg_3d_nds.py),patches/local,$(MAIN_REPO)/patches/local)
rom payload verify verify-vol2: export BOUNDLESS_LOCAL_EXTENSION := patches/local/battle_bg_3d_nds.py
ROM_3D := _3d
CIA_3D := -3d
endif
VOL1_ROM := build/nds/bb2_vol1$(ROM_3D).nds
VOL2_ROM := build/nds/bb2_vol2$(ROM_3D).nds

# BOUNDLESS_VARIANT=vol1 packages Vol. I for the 3DS instead of Vol. II.
ifeq ($(BOUNDLESS_VARIANT),vol1)
CIA_OUT := build/cia-variants/boundless-b2-vol1$(CIA_3D)/bb2_vol1$(ROM_3D).cia
else
CIA_OUT := build/cia-variants/boundless-b2$(CIA_3D)/bb2_vol2$(ROM_3D).cia
endif
VOL3_CIA := build/cia-variants/boundless-vol3/bb2_vol3$(ROM_3D).cia
SINNOH_ROM ?= $(shell $(PYTHON) tools/workspace.py sinnoh 2>/dev/null)
ifneq ($(filter-out none,$(strip $(SINNOH_ROM))),)
export SINNOH_ROM
VOL3_REGION_PAK := --sinnoh-rom "$$SINNOH_ROM"
VOL3_REGION_CIA := --sinnoh
VOL3_CIA := build/sinnoh/vol3/stage/bb2_vol3$(ROM_3D).cia
endif
NSA_HOST ?= 10.0.0.46:8080

BG_FLAG    := $(if $(CIA_3D),--local-3d-bgs)
BUILD_ELF  := $(PYTHON) tools/port/build_sdk.py $(if $(CLEAN),--clean)
BRIDGE     := $(PYTHON) tools/port/boundless_bridge.py
BRIDGE_FLAGS = $(BG_FLAG) $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)")
BRIDGE_SYNC  = $(BRIDGE) sync --rebuild-elf $(if $(CLEAN),--clean-elf) $(BRIDGE_FLAGS) $(SYNC_FLAGS)
NSA_INSTALL := $(PYTHON) .agents/skills/install-to-3ds/scripts/nsa_tool.py install
UNITTEST   := $(PYTHON) tools/run_tests.py

need_file   = @test -f "$(1)" || { echo "ERROR: $(1) not found. Run '$(2)' first."; exit 1; }
public_only = @test "$(LOCAL_3D_BGS)" != "1" || { echo "ERROR: '$@' is a public release and must never use LOCAL_3D_BGS=1."; exit 1; }

include nds/Makefile

.PHONY: help
help:
	@awk -F':.*## ' '/^##@/ {printf "\n%s\n", substr($$0, 5)} /^[a-z0-9-]+:.*## / {printf "  %-20s %s\n", $$1, $$2}' Makefile
	@printf "\n%s\n" "Options: LOCAL_3D_BGS=1 | BOUNDLESS_VARIANT=vol1 | CLEAN=1 (fresh 3DS workspace) | NSA_HOST=ip:port"

##@ Setup & health
.PHONY: doctor setup bootstrap base-roms cia-tools import-check check-port-patches check-patches update-upstream clean
doctor: ## Check the NDS, 3DS and web environment
	$(PYTHON) tools/doctor.py

setup: ## Create .venv with the Python dependencies
	@base_py="$(BASE_PYTHON)"; \
	uv_bin=$$(command -v uv 2>/dev/null || ([ -x "$(HOME)/.proto/shims/uv" ] && echo "$(HOME)/.proto/shims/uv") || true); \
	if [ -n "$$uv_bin" ]; then \
		"$$uv_bin" venv --python "$$base_py" .venv && "$$uv_bin" pip install --python .venv/bin/python3 -r requirements.txt; \
	else \
		"$$base_py" -m venv .venv && .venv/bin/python3 -m pip install --upgrade pip -r requirements.txt; \
	fi

bootstrap: ## Fetch the pinned 3DS upstreams
	$(PYTHON) tools/port/bootstrap.py

base-roms: ## Patch a clean Black 2 into roms/boundless_black2.nds
	@mkdir -p roms
	@test -n "$(BLACK2_ROM)" || { echo "ERROR: Clean Black 2 ROM not found."; exit 1; }
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(BB2_PATCH)" roms/boundless_black2.nds

cia-tools: ## Build the pinned makerom and bannertool
	@bash tools/port/build_cia_tools.sh $(CURDIR)/build/cia-tools

import-check: ## Verify 3ds_port/ against upstream.lock
	$(PYTHON) tools/port/import_ezequiel.py --component all --check

check-port-patches: ## Verify the 3DS patch stacks apply and are canonical
	$(PYTHON) tools/port/patch_stack.py check

check-patches: ## Verify the NDS upstream patches and look for updates
	$(PYTHON) tools/nds/update_patches.py --check

update-upstream: ## Pull the NDS upstream patches
	$(PYTHON) tools/nds/update_patches.py --pull

clean: ## Delete build/
	rm -rf build

##@ NDS
.PHONY: nds rom vol2 verify verify-vol2 handoff release xdelta vol1-xdelta vol1-from-black2-xdelta vol2-xdelta
nds: rom verify vol2 verify-vol2 $(if $(CIA_3D),,handoff) ## Build and verify Vol. I + Vol. II

rom: payload ## Build Vol. I
	@test -n "$(BB2_ROM)" || { echo "ERROR: roms/boundless_black2.nds not found. Run 'make base-roms' first."; exit 1; }
	$(PYTHON) tools/nds/build_patch.py --out "$(VOL1_ROM)"

vol2: vol2-abilities ## Build Vol. II on top of Vol. I
	$(call need_file,$(VOL1_ROM),make rom)
	$(PYTHON) tools/vol2/build_vol2.py --base "$(VOL1_ROM)" --out "$(VOL2_ROM)"

verify: payload ## Verify the Vol. I ROM
	$(PYTHON) tools/nds/verify_rom.py --rom "$(VOL1_ROM)"

verify-vol2: payload vol2-abilities ## Verify the Vol. II ROM
	$(call need_file,$(VOL2_ROM),make vol2)
	$(PYTHON) tools/nds/verify_rom.py --rom "$(VOL2_ROM)" --with-vol2

handoff: ## Write build/handoff.json for the 3DS build
	$(PYTHON) tools/nds/emit_handoff.py

# tools/release_cia.py runs these targets itself, except that it converts vol1-xdelta from the website patch.
release: ## Build the public NDS xdeltas
	$(public_only)
	@$(MAKE) rom verify xdelta vol2-xdelta handoff
	$(PYTHON) tools/release_notices.py build/release

# Search every 16th source byte: a third of level 9's memory and two thirds of its time, for the same size.
XDELTA_ENCODE := -9 -C 16,16,4,16,4,36,70

# $(call make_xdelta,source,target,patch): encode, then prove that decoding gives the target back.
define make_xdelta
	@mkdir -p build/release
	$(XDELTA3) -f -e $(XDELTA_ENCODE) -B 536870912 -s "$(1)" "$(2)" "$(3)"
	$(XDELTA3) -d -c -B 536870912 -s "$(1)" "$(3)" | cmp "$(2)" -
endef

xdelta: vol1-xdelta vol1-from-black2-xdelta

vol1-xdelta:
	$(call need_file,$(VOL1_ROM),make rom)
	$(call make_xdelta,$(BB2_ROM),$(VOL1_ROM),build/release/boundless-black-2-v1.1.0-vol1.xdelta)

vol1-from-black2-xdelta:
	$(call need_file,$(VOL1_ROM),make rom)
	$(if $(BLACK2_ROM),$(call make_xdelta,$(BLACK2_ROM),$(VOL1_ROM),build/release/boundless-black-2-v1.1.0-vol1-from-black2.xdelta))

vol2-xdelta: vol2 verify-vol2
	$(call make_xdelta,$(VOL1_ROM),$(VOL2_ROM),build/release/boundless-black2-vol2.xdelta)

##@ Campaign data
.PHONY: validate-vol2 validate-vol3 doctrine-vol3 audit-teams audit-vol2 audit-items audit-design audit-progression refresh-progression verify-docs
VALIDATE_VOL2 := $(PYTHON) tools/vol2/validate_vol2.py
BALANCE_REPORT := --balance-report build/nds/vol2_balance.json
ITEM_REPORT    := --item-report build/nds/vol2_items.json

validate-vol2: audit-teams-vol2 ## Check Vol. II data against the doctrine
	$(VALIDATE_VOL2)

validate-vol3: audit-teams-vol3 ## Check Vol. III data and native tables against the trilogy rules
	$(PYTHON) tools/vol3/validate_vol3_trilogy.py

doctrine-vol3: ## Run Vol. II's doctrine over all three acts (needs the Vol. II ROM)
	$(PYTHON) tools/vol3/doctrine.py

.PHONY: audit-teams-vol2 audit-teams-vol3
audit-teams: audit-teams-vol2 audit-teams-vol3

audit-teams-vol2 audit-teams-vol3:
	$(PYTHON) -m tools.vol2.team_design --volume $(@:audit-teams-%=%)

audit-vol2: ## Write the balance report
	$(VALIDATE_VOL2) $(BALANCE_REPORT)

audit-items: ## Write the item report
	$(VALIDATE_VOL2) $(ITEM_REPORT)

audit-design: audit-teams-vol2 ## Write the balance, item and design reports
	$(VALIDATE_VOL2) $(BALANCE_REPORT) $(ITEM_REPORT)
	$(PYTHON) tools/vol2/audit_vol2_design.py > build/nds/vol2_design_audit.json.tmp
	mv build/nds/vol2_design_audit.json.tmp build/nds/vol2_design_audit.json

audit-progression: audit-vol2 ## Write the progression report
	$(PYTHON) tools/vol2/vol2_progression.py

refresh-progression: ## Accept reviewed progression changes
	$(VALIDATE_VOL2) --refresh-progression $(BALANCE_REPORT)

.PHONY: verify-vol2-docs verify-methodology
verify-docs: verify-vol2-docs verify-methodology ## Check the generated docs and methodology data

verify-vol2-docs:
	$(PYTHON) tools/vol2/verify_docs.py

verify-methodology:
	$(PYTHON) tools/guide/methodology_data.py --check

##@ New 3DS
.PHONY: 3ds 3ds-elf 3ds-debug 3ds-cia 3ds-status install-3ds repackage \
	3ds-vol3 3ds-vol3-pak 3ds-vol3-elf 3ds-vol3-debug 3ds-vol3-cia install-3ds-vol3 \
	sdk resident resident-debug resident-test game-cia
3ds: ## Build NDS, then the 3DS ELF and CIA
	$(BRIDGE_SYNC) --build-nds

3ds-elf: ## Build the 3DS ELF only
	$(BUILD_ELF) --compat boundless-b2 $(BG_FLAG)

3ds-debug: ## Build the debug ELF that the testbed needs
	$(BUILD_ELF) --compat boundless-b2 --debug $(BG_FLAG)

3ds-cia: ## Build the ELF and CIA from the current NDS ROM
	$(BRIDGE_SYNC)

3ds-status: ## Compare the staged CIA with the NDS ROM
	$(BRIDGE) status $(BRIDGE_FLAGS)

install-3ds: 3ds ## Build and install over Wi-Fi (NSA)
	$(NSA_INSTALL) "$(CIA_OUT)" --host "$(NSA_HOST)"

VARIANT ?= boundless
repackage: ## Repackage a staged CIA (VARIANT=boundless|black2|white2|DIR)
	$(PYTHON) tools/port/build_cia.py --repackage $(VARIANT)

# Vol. III's pak builds on the Vol. II ROM, which builds on the Vol. I ROM that picks the 3D backgrounds.
3ds-vol3: nds 3ds-vol3-cia ## Build Vol. III end to end

3ds-vol3-pak: ## Pack the Vol. II and Black ROMs for Vol. III
	$(PYTHON) tools/vol3/build_vol3_pak.py $(BG_FLAG) $(VOL3_REGION_PAK)

3ds-vol3-elf: ## Build the Vol. III ELF only
	$(BUILD_ELF) --compat boundless-vol3 $(BG_FLAG)

3ds-vol3-debug: ## Build the Vol. III debug ELF
	$(BUILD_ELF) --compat boundless-vol3 --debug $(BG_FLAG)

3ds-vol3-cia: 3ds-vol3-pak 3ds-vol3-elf ## Build the Vol. III pak, ELF and CIA
	$(PYTHON) tools/vol3/build_vol3_cia.py $(BG_FLAG) $(VOL3_REGION_CIA)

install-3ds-vol3: 3ds-vol3 ## Build Vol. III and install over Wi-Fi (NSA)
	$(NSA_INSTALL) "$(VOL3_CIA)" --host "$(NSA_HOST)"

sdk:
	$(BUILD_ELF) --game both --stage sdk

resident: ## Build plain Black 2 and White 2
	$(BUILD_ELF) --game both

resident-debug: ## Build plain Black 2 and White 2 with debug hooks
	$(BUILD_ELF) --game both --debug

resident-test: ## Build the PICA200 pixel oracle
	$(PYTHON) tools/port/build_resident_test.py

game-cia: ## Package plain Black 2 or White 2 (GAME= ROM= PACK= MANIFEST= ELF=)
	$(PYTHON) tools/port/build_cia.py --banner 3d $(if $(GAME),--game "$(GAME)") $(if $(ROM),--rom "$(ROM)") \
		$(if $(PACK),--pack "$(PACK)") $(if $(MANIFEST),--manifest "$(MANIFEST)") $(if $(ELF),--elf "$(ELF)")

##@ Tests
RUFF ?= $(PYTHON) -m ruff
.PHONY: check lint content-safety test ci-nds ci-3ds test-3ds-host test-fast test-vol2 test-nds test-3ds test-parity test-battles test-manic test-banner
check: lint content-safety import-check check-port-patches payload vol2-abilities ci-nds ci-3ds ## What CI checks, without the web app and 3DS builds

lint: ## Lint every Python file
	$(RUFF) check

content-safety: ## Scan tracked files for ROMs, packages, extracted binaries, oversized blobs, and secrets
	$(PYTHON) tools/content_safety.py

test: ci-nds test-3ds-host ## All host tests

ci-nds: ## ROM-free NDS and Vol. II checks
	$(ARM_CC) $(NDS_CFLAGS) -fsyntax-only nds/payload/*.c nds/overlays/*.c nds/jukebox/*.c shared/*.c
	$(UNITTEST) \
		tests.nds.test_battle_ai_policy tests.nds.test_vol2_abilities tests.nds.test_ow_temperament \
		tests.nds.test_local_extensions tests.nds.test_layer1_backports tests.nds.test_guide_chronology \
		tests.nds.test_campaign_snapshot tests.nds.test_json tests.nds.test_analyze_tracked_hacks \
		tests.nds.test_map_pathfinder tests.nds.test_battle_driver tests.nds.test_clean_worktree tests.nds.test_content_safety

ci-3ds: audit-teams ## ROM-free 3DS checks
	$(UNITTEST) \
		tests.port.test_build_guardrails tests.port.test_toolchain tests.port.test_build_policy tests.port.test_demo3d_opt \
		tests.port.test_import_ezequiel tests.port.test_jukebox tests.port.test_pack_cache_budget \
		tests.port.test_save_abi_layout tests.port.test_save_image tests.port.test_save_editor_converter \
		tests.port.test_vol2_ai_policy tests.port.test_hm_field_policy tests.port.test_replay_clock tests.port.test_species_ids \
		tests.port.test_replay_frames tests.port.test_rom_hack_recipe tests.port.test_release_safety \
		tests.port.test_unified_testbed tests.port.test_manic_testbed tests.port.test_testbed_remote tests.port.test_vol3_compat tests.port.test_hgss_to_bw2_map tests.port.test_vol3_story_scripts tests.port.test_johto_option_a_trainers tests.port.test_vol3_dragon_branching tests.port.test_vol3_act2_and_gyms tests.port.test_vol3_johto_siege tests.port.test_vol3_stage_exits tests.port.test_cinematic_director tests.port.test_story_harness
	$(PYTHON) tools/port/build_cia.py --validate-only

test-3ds-host: check-port-patches ## Every 3DS host test (needs bootstrap)
	$(UNITTEST) $(subst /,.,$(basename $(wildcard tests/port/test_*.py)))
	$(PYTHON) tools/port/test_pack.py
	$(PYTHON) tools/port/build_cia.py --validate-only

VOL2_GATES := tests.nds.test_vol2_gates.TestVol2Gates
test-fast: validate-vol2 ## Vol. II doctrine and its fast gates
	$(PYTHON) tools/vol2/verify_docs.py
	$(UNITTEST) \
		tests.nds.test_vol2_balance tests.nds.test_battle_ai_policy tests.nds.test_vol2_abilities \
		$(VOL2_GATES).test_01_clean_baseline_and_docs_pass \
		$(VOL2_GATES).test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks \
		$(VOL2_GATES).test_41_cameo_held_mega_stones_ether_and_c_payload_sync \
		$(VOL2_GATES).test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks \
		$(VOL2_GATES).test_43_distinct_dungeon_land_pools_and_johto_stage_reachability \
		$(VOL2_GATES).test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp

test-vol2: audit-teams-vol2 vol2-abilities ## Every Vol. II gate
	$(UNITTEST) tests.nds.test_vol2_balance tests.nds.test_campaign_snapshot tests.nds.test_vol2_gates

test-nds: ## Headless NDS smoke scenarios
	$(PYTHON) tools/testbed.py run --platform nds --tag smoke

test-3ds: ## Headless 3DS smoke scenarios
	$(PYTHON) tools/testbed.py run --platform 3ds --tag smoke

test-parity: ## The same scenarios on NDS and 3DS
	$(PYTHON) tools/testbed.py run --platform both --tag parity

test-battles: ## Parallel NDS battle lab (BATTLE_FLAGS=)
	$(PYTHON) tools/nds/battle_lab.py run all $(BATTLE_FLAGS)

test-manic: ## Manic EMU core scenarios
	$(PYTHON) tools/port/manic_testbed.py

BANNER := $(wildcard build/cia-variants/boundless-b2/bb2_vol2.bnr)
test-banner: ## HOME Menu banner tests, plus Azahar when one is staged
	$(UNITTEST) tests.port.test_banner_harness
	$(if $(BANNER),$(PYTHON) tools/port/banner3d/harness.py --bnr $(BANNER) --azahar-probe,@echo "No staged banner: unit tests only")

##@ Strategy Guide
.PHONY: guide guide-maps guide-pages serve-pages web-dev test-web audit-contrast release-pages release-web release-web-local \
	need-vol2-rom research-charts research-stats
.PHONY: guide-data
WEB_MODULES := web/node_modules
MAP_RENDER  := build/nds/nds_map_render
MAPS        := build/guide_assets/maps/maps_manifest.json
UNPACK_WEB  := $(PYTHON) tools/guide/export_web_data.py --unpack --web web

guide-data: ## Verify or unpack the tracked guide snapshot
	$(UNPACK_WEB)

$(WEB_MODULES):
	cd web && bun install --frozen-lockfile --prefer-offline

$(MAP_RENDER): tools/guide/nds_map_render.c
	@mkdir -p $(@D)
	$(ARM_CC) -O3 -Wall -Wextra $< -o $@ -lz -lm

need-vol2-rom:
	$(call need_file,$(VOL2_ROM),make vol2)

$(MAPS): tools/guide/render_all_maps.py $(wildcard $(VOL2_ROM)) | need-vol2-rom $(MAP_RENDER)
	$(PYTHON) tools/guide/render_all_maps.py

data/guide/rom_ani.bin: $(wildcard $(VOL2_ROM)) | need-vol2-rom
	$(PYTHON) tools/guide/export_rom_ani.py

guide: need-vol2-rom $(MAPS) data/guide/rom_ani.bin $(WEB_MODULES) ## Rebuild the guide from the Vol. II ROM
	$(PYTHON) tools/guide/methodology_data.py
	$(PYTHON) tools/guide/build_full_guide.py
	$(PYTHON) tools/guide/export_guide_extras.py --rom "$(VOL2_ROM)"
	cd web && bun run check && bun run build

guide-maps: need-vol2-rom $(MAP_RENDER) ## Render every map again
	$(PYTHON) tools/guide/render_all_maps.py

guide-pages: guide-data $(WEB_MODULES) ## Build the site from the tracked guide data
	cd web && bun run check && bun run build

serve-pages: guide-pages ## Build and preview the site on port 4173
	cd web && bun run preview --host 127.0.0.1 --port 4173

web-dev: guide-data $(WEB_MODULES) ## Run the Vite dev server
	cd web && bun run dev

test-web: guide-data $(WEB_MODULES) ## Every web check
	cd web && bun run verify

audit-contrast: guide-data $(WEB_MODULES) ## Browser contrast audit
	cd web && bun run build && bunx playwright-core install chromium && \
		bun run audit:contrast -- --only modal:tracker --themes dark,light

WEB_RELEASE := env -u BOUNDLESS_LOCAL_EXTENSION -u BOUNDLESS_LOCAL_3D_BGS -u LOCAL_FEATURES_MK -u SINNOH_ROM LOCAL_3D_BGS=0 PUBLIC_RELEASE=1 \
	$(PYTHON) tools/release_cia.py

release-pages: ## Prepare the Pages patch bundle and receipt
	$(public_only)
	$(WEB_RELEASE) --pages --alpha --chunk-mb 16

release-web: ## Build website deltas (BASE_URL= RELEASE_FLAGS=)
	$(public_only)
	$(WEB_RELEASE) $(if $(BASE_URL),--base-url "$(BASE_URL)") $(RELEASE_FLAGS)

release-web-local: ## Build website deltas into web/public for preview
	$(public_only)
	$(WEB_RELEASE) --stage-web-public $(RELEASE_FLAGS)

research-charts research-stats:
	$(call need_file,research/romhack_analysis.sqlite,see research/README.md)
	$(PYTHON) research/scripts/$(if $(filter %charts,$@),analyze_unbound_heartfelt,analyze_tracked_hacks).py
