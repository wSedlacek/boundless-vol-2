# boundless-vol-2 — Unified NDS Vol. I + Vol. II, Native New 3DS Port & Strategy Guide
SHELL := /bin/zsh
.DEFAULT_GOAL := help

PYTHON      ?= $(shell [ -x .venv/bin/python3 ] && echo .venv/bin/python3 || echo python3)
XDELTA3     ?= xdelta3
ARM_CC      ?= $(shell [ -x /usr/bin/clang ] && echo /usr/bin/clang || echo clang)
LLVM_SEARCH := $(shell for d in "" "$(HOME)/.swiftly/bin/" "/opt/homebrew/opt/llvm/bin/" "/usr/local/opt/llvm/bin/" "$(HOME)/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin/"; do \
	if "$${d}ld.lld" --version >/dev/null 2>&1; then echo "$$d"; break; fi; done)
ARM_LD      ?= $(LLVM_SEARCH)ld.lld
ARM_OBJCOPY ?= $(LLVM_SEARCH)llvm-objcopy
LLVM_NM     ?= $(LLVM_SEARCH)llvm-nm

MAIN_REPO   := $(shell d=$$(git rev-parse --git-common-dir 2>/dev/null); if [ "$$d" = ".git" ]; then pwd; elif [ -n "$$d" ]; then dirname "$$d"; fi)
BLACK2_ROM  ?= $(shell for p in \
	"roms/Pokémon Black 2 (USA, Europe).nds" "roms/Pokémon Black 2 (USA, Europe).nds" "roms/black2.nds" \
	"$(MAIN_REPO)/roms/Pokémon Black 2 (USA, Europe).nds" "$(MAIN_REPO)/roms/Pokémon Black 2 (USA, Europe).nds" "$(MAIN_REPO)/roms/black2.nds" \
	"$(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds" "$(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds"; do \
	[ -f "$$p" ] && echo "$$p" && break; done)

BB2_PATCH             := patches/nds/upstream/boundless-black-2-v1.1.0.xdelta
BB2_ROM               := $(shell for p in "roms/boundless_black2.nds" "$(MAIN_REPO)/roms/boundless_black2.nds"; do [ -f "$$p" ] && echo "$$p" && break; done)
BB2_ROM_OUT           := roms/boundless_black2.nds
LOCAL_3D_BGS          ?= 0
ifeq ($(LOCAL_3D_BGS),1)
rom payload verify verify-vol2: export BOUNDLESS_LOCAL_EXTENSION := patches/local/battle_bg_3d_ext.py
PORT_3D_FLAG          := --local-3d-bgs
VOL1_ROM              := build/nds/bb2_vol1_3d.nds
VOL2_ROM              := build/nds/bb2_vol2_3d.nds
CIA_BG_SUFFIX         := -3d
else
PORT_3D_FLAG          :=
VOL1_ROM              := build/nds/bb2_vol1.nds
VOL2_ROM              := build/nds/bb2_vol2.nds
CIA_BG_SUFFIX         :=
endif
ifeq ($(BOUNDLESS_VARIANT),vol1)
CIA_OUT               := build/cia-variants/boundless-b2-vol1$(CIA_BG_SUFFIX)/$(notdir $(VOL1_ROM:.nds=.cia))
else
CIA_OUT               := build/cia-variants/boundless-b2$(CIA_BG_SUFFIX)/$(notdir $(VOL2_ROM:.nds=.cia))
endif
OUT_BB2_XDELTA        := build/release/boundless-black-2-v1.1.0-vol1.xdelta
OUT_B2_XDELTA         := build/release/boundless-black-2-v1.1.0-vol1-from-black2.xdelta
OUT_VOL2_XDELTA      := build/release/boundless-black2-vol2.xdelta

CIA_TOOLS := $(CURDIR)/build/cia-tools
VARIANT   ?= boundless
NSA_HOST  ?= 10.0.0.46:8080
PORT_ENV  := PYTHONPATH=.:tools/port

include nds/Makefile

.NOTPARALLEL:
.PHONY: help doctor setup bootstrap import-check check-patches update-upstream clean \
	base-roms rom vol2 nds dev release handoff verify verify-vol2 \
	xdelta vol2-xdelta validate-vol2 audit-vol2 audit-teams audit-items audit-design audit-progression refresh-progression \
	baseline sdk core game resident resident-debug 3ds 3ds-elf 3ds-debug 3ds-cia install-3ds \
	3ds-vol3 3ds-vol3-pak 3ds-vol3-elf 3ds-vol3-debug 3ds-vol3-clean 3ds-vol3-cia install-3ds-vol3 \
	boundless boundless-debug boundless-clean boundless-cia \
	boundless-status boundless-sync boundless-full resident-test cia-tools game-cia game-cia-validate repackage \
	ci-nds ci-3ds ci-core test-ci test test-3ds-host test-fast test-nds test-3ds test-manic test-parity test-battles test-vol2 test-banner test-web audit-contrast verify-docs \
	guide-maps guide guide-pages serve-pages web-dev release-web release-web-local release-pages research-charts research-stats

help:
	@echo "boundless-vol-2 (NDS Vol. I + Vol. II · Native New 3DS · Strategy Guide)"
	@echo "  Default Builds:  nds | 3ds | 3ds-cia | install-3ds   (add LOCAL_3D_BGS=1 for local 3D battle backgrounds)"
	@echo "  Health & Setup:  doctor | setup | bootstrap | import-check | check-patches | clean"
	@echo "  NDS & Vol. II:     base-roms | payload | rom | vol2 | nds | release | verify | verify-vol2 | validate-vol2 | audit-vol2"
	@echo "  Native 3DS:      3ds | 3ds-elf | 3ds-debug | 3ds-cia | install-3ds | boundless-clean | game | resident-debug | game-cia | cia-tools"
	@echo "  Tests & Parity:  ci-nds | ci-3ds | test | test-fast | test-nds | test-3ds | test-manic | test-parity | test-battles | test-banner | test-web | verify-docs"
	@echo "  Guide & Web:     guide | guide-maps | guide-pages | web-dev | serve-pages | release-web | release-web-local | release-pages"

# ---- Health & Setup ----
doctor:
	PYTHONPATH=. $(PYTHON) tools/doctor.py

setup:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip -r requirements.txt

bootstrap:
	$(PORT_ENV) python3 tools/port/bootstrap.py

import-check:
	$(PORT_ENV) python3 tools/port/import_ezequiel.py --source build/upstream/ezequiel --component all --check

check-patches:
	PYTHONPATH=. $(PYTHON) tools/nds/update_patches.py --check

update-upstream:
	PYTHONPATH=. $(PYTHON) tools/nds/update_patches.py --pull

clean:
	rm -rf build output

# ---- NDS Layer 1 & Layer 2 Vol. II ----
base-roms:
	@mkdir -p roms
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found." && exit 1)
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(BB2_PATCH)" "$(BB2_ROM_OUT)"

rom: payload
	@test -n "$(BB2_ROM)" && test -f "$(BB2_ROM)" || (echo "ERROR: Missing base ROM roms/boundless_black2.nds. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/build_patch.py --out "$(VOL1_ROM)"

vol2: vol2-abilities
	@test -f "$(VOL1_ROM)" || (echo "ERROR: $(VOL1_ROM) not found. Run 'make rom' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/vol2/build_vol2.py --base "$(VOL1_ROM)" --out "$(VOL2_ROM)"

ifeq ($(LOCAL_3D_BGS),1)
nds dev: rom vol2 verify-vol2
else
nds dev: rom vol2 verify-vol2 handoff
endif

release:
	@test "$(LOCAL_3D_BGS)" != "1" || (echo "ERROR: Public 'make release' must never use LOCAL_3D_BGS=1." && exit 1)
	@$(MAKE) LOCAL_3D_BGS=0 rom verify xdelta vol2-xdelta handoff
	$(PYTHON) tools/release_notices.py build/release

handoff:
	PYTHONPATH=. $(PYTHON) tools/nds/emit_handoff.py

verify: payload
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py --rom "$(VOL1_ROM)"

verify-vol2: payload vol2-abilities
	@test -f "$(VOL2_ROM)" || (echo "ERROR: $(VOL2_ROM) not found. Run 'make vol2' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py --rom "$(VOL2_ROM)" --with-vol2

validate-vol2: audit-teams
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py

audit-vol2:
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py --balance-report build/nds/vol2_balance.json

audit-items:
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py --item-report build/nds/vol2_items.json

audit-teams:
	PYTHONPATH=. $(PYTHON) -m tools.vol2.team_design

audit-design: audit-teams
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py --balance-report build/nds/vol2_balance.json --item-report build/nds/vol2_items.json
	PYTHONPATH=. $(PYTHON) tools/vol2/audit_vol2_design.py > build/nds/vol2_design_audit.json.tmp
	mv build/nds/vol2_design_audit.json.tmp build/nds/vol2_design_audit.json

audit-progression: audit-vol2
	PYTHONPATH=. $(PYTHON) tools/vol2/vol2_progression.py

refresh-progression:
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py --refresh-progression --balance-report build/nds/vol2_balance.json

xdelta:
	@mkdir -p build/release
	@test -f "$(VOL1_ROM)" || (echo "ERROR: $(VOL1_ROM) not found. Run 'make rom' first." && exit 1)
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(BB2_ROM)" "$(VOL1_ROM)" "$(OUT_BB2_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(BB2_ROM)" "$(OUT_BB2_XDELTA)" build/nds/_verify_bb2.nds
	@cmp -s "$(VOL1_ROM)" build/nds/_verify_bb2.nds || (echo "ERROR: BB2 xdelta mismatch!" && rm -f build/nds/_verify_bb2.nds && exit 1)
	@rm -f build/nds/_verify_bb2.nds
	@if [ -f "$(BLACK2_ROM)" ]; then \
		set -e; \
		$(XDELTA3) -f -e -9 -B 536870912 -s "$(BLACK2_ROM)" "$(VOL1_ROM)" "$(OUT_B2_XDELTA)"; \
		$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(OUT_B2_XDELTA)" build/nds/_verify_b2.nds; \
		cmp -s "$(VOL1_ROM)" build/nds/_verify_b2.nds || (echo "ERROR: Black 2 xdelta mismatch!" && rm -f build/nds/_verify_b2.nds && exit 1); \
		rm -f build/nds/_verify_b2.nds; \
	fi

vol2-xdelta: vol2
	@mkdir -p build/release
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(VOL1_ROM)" "$(VOL2_ROM)" "$(OUT_VOL2_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(VOL1_ROM)" "$(OUT_VOL2_XDELTA)" build/nds/_verify_vol2.nds
	@cmp -s "$(VOL2_ROM)" build/nds/_verify_vol2.nds || (echo "ERROR: Vol. II xdelta mismatch!" && rm -f build/nds/_verify_vol2.nds && exit 1)
	@rm -f build/nds/_verify_vol2.nds
	@$(MAKE) PYTHON="$(PYTHON)" verify-vol2

# ---- Native New 3DS Engine & CIA Packaging ----
baseline:
	$(PORT_ENV) python3 tools/port/build_baseline.py --game both

sdk:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage sdk

core:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage core

game resident:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage resident

resident-debug:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage resident --debug

3ds-elf:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2 $(PORT_3D_FLAG)

boundless: 3ds-elf

3ds-debug:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2 --debug $(PORT_3D_FLAG)

boundless-debug: 3ds-debug

boundless-clean:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2 --clean $(PORT_3D_FLAG)

boundless-status:
	$(PORT_ENV) $(PYTHON) tools/port/boundless_bridge.py status $(PORT_3D_FLAG) $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)")

3ds-cia:
	$(PORT_ENV) $(PYTHON) tools/port/boundless_bridge.py sync --rebuild-elf $(PORT_3D_FLAG) $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)") $(SYNC_FLAGS)

boundless-sync: 3ds-cia
boundless-cia: 3ds-cia

3ds:
	$(PORT_ENV) $(PYTHON) tools/port/boundless_bridge.py sync --build-nds --rebuild-elf $(PORT_3D_FLAG) $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)") $(SYNC_FLAGS)

boundless-full: 3ds

install-3ds: 3ds
	python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py install "$(CIA_OUT)" --host "$(NSA_HOST)"

# ---- Boundless Vol. 3 (3DS-Exclusive Dual-Era: BW1 Prologue + BW2 + Post-Game) ----
# Vol. I picks the 3D battle backgrounds (Definitive, or local HQ with LOCAL_3D_BGS=1);
# Vol. II builds on that Vol. I ROM and Vol. III builds on that Vol. II ROM.
3ds-vol3-pak:
	PYTHONPATH=. $(PYTHON) tools/vol3/build_vol3_pak.py $(PORT_3D_FLAG)

3ds-vol3-elf:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-vol3 $(PORT_3D_FLAG)

3ds-vol3-debug:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-vol3 --debug $(PORT_3D_FLAG)

3ds-vol3-clean:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-vol3 --clean $(PORT_3D_FLAG)

3ds-vol3-cia: 3ds-vol3-pak 3ds-vol3-elf
	$(PORT_ENV) python3 tools/vol3/build_vol3_cia.py $(PORT_3D_FLAG)

3ds-vol3: nds 3ds-vol3-cia

install-3ds-vol3: 3ds-vol3
	python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py install build/cia-variants/boundless-vol3/bb2_vol3$(if $(filter 1,$(LOCAL_3D_BGS)),_3d).cia --host "$(NSA_HOST)"

resident-test:
	$(PORT_ENV) python3 tools/port/build_resident_test.py

cia-tools:
	@bash tools/port/build_cia_tools.sh $(CIA_TOOLS)

game-cia-validate:
	$(PORT_ENV) python3 tools/port/build_cia.py --validate-only

game-cia:
	@$(PORT_ENV) python3 tools/port/build_cia.py \
		$(if $(GAME),--game "$(GAME)") $(if $(ROM),--rom "$(ROM)") \
		$(if $(PACK),--pack "$(PACK)") $(if $(MANIFEST),--manifest "$(MANIFEST)") \
		$(if $(ELF),--elf "$(ELF)") --banner 3d

repackage:
	$(PORT_ENV) python3 tools/port/build_cia.py --repackage $(VARIANT)

# ---- Testing, CI & Parity ----
ci-nds:
	$(ARM_CC) $(NDS_CFLAGS) -fsyntax-only nds/payload/*.c nds/overlays/*.c shared/*.c
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.nds.test_battle_ai_policy tests.nds.test_vol2_abilities tests.nds.test_ow_temperament \
		tests.nds.test_local_extensions tests.nds.test_layer1_backports tests.nds.test_guide_chronology \
		tests.nds.test_campaign_snapshot tests.nds.test_json tests.nds.test_analyze_tracked_hacks \
		tests.nds.test_map_pathfinder tests.nds.test_battle_driver tests.nds.test_clean_worktree

ci-core: ci-nds

ci-3ds:
	$(PORT_ENV) python3 -m unittest -v \
		tests.port.test_build_baseline tests.port.test_build_policy tests.port.test_demo3d_opt \
		tests.port.test_import_ezequiel tests.port.test_jukebox tests.port.test_pack_cache_budget \
		tests.port.test_save_abi_layout tests.port.test_save_image tests.port.test_save_editor_converter \
		tests.port.test_vol2_ai_policy tests.port.test_replay_clock \
		tests.port.test_replay_frames tests.port.test_rom_hack_recipe tests.port.test_release_safety \
		tests.port.test_unified_testbed tests.port.test_manic_testbed tests.port.test_testbed_remote tests.port.test_vol3_compat
	$(PORT_ENV) python3 tools/port/build_cia.py --validate-only

test-ci: ci-3ds

test-3ds-host:
	$(PORT_ENV) python3 -m unittest discover -s tests/port -p 'test_*.py' -v
	$(PORT_ENV) python3 tools/port/test_pack.py
	$(PORT_ENV) python3 tools/port/build_cia.py --validate-only

test: ci-nds test-3ds-host

test-banner:
	$(PORT_ENV) python3 -m unittest tests.port.test_banner_harness -v
	@if [ -f build/cia-variants/boundless-b2/bb2_vol2.bnr ]; then \
		$(PORT_ENV) python3 tools/port/banner3d/harness.py --bnr build/cia-variants/boundless-b2/bb2_vol2.bnr --azahar-probe; \
	elif [ -f build/cia-variants/boundless-b2/boundless-b2.bnr ]; then \
		$(PORT_ENV) python3 tools/port/banner3d/harness.py --bnr build/cia-variants/boundless-b2/boundless-b2.bnr --azahar-probe; \
	else \
		echo "test-banner: no staged banner/pack; unit tests only"; \
	fi

test-fast: audit-teams
	PYTHONPATH=. $(PYTHON) tools/vol2/validate_vol2.py
	PYTHONPATH=. $(PYTHON) tools/vol2/verify_docs.py
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.nds.test_vol2_balance tests.nds.test_battle_ai_policy tests.nds.test_vol2_abilities \
		tests.nds.test_vol2_gates.TestVol2Gates.test_01_clean_baseline_and_docs_pass \
		tests.nds.test_vol2_gates.TestVol2Gates.test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks \
		tests.nds.test_vol2_gates.TestVol2Gates.test_41_cameo_held_mega_stones_ether_and_c_payload_sync \
		tests.nds.test_vol2_gates.TestVol2Gates.test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks \
		tests.nds.test_vol2_gates.TestVol2Gates.test_43_distinct_dungeon_land_pools_and_johto_stage_reachability \
		tests.nds.test_vol2_gates.TestVol2Gates.test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp

test-nds:
	$(PORT_ENV) $(PYTHON) tools/testbed.py run --platform nds --tag smoke

test-3ds:
	$(PORT_ENV) $(PYTHON) tools/testbed.py run --platform 3ds --tag smoke

test-manic:
	$(PORT_ENV) $(PYTHON) tools/port/manic_testbed.py

test-parity:
	$(PORT_ENV) $(PYTHON) tools/testbed.py run --platform both --tag parity

test-battles:
	PYTHONPATH=. $(PYTHON) tools/nds/battle_lab.py run all $(BATTLE_FLAGS)

test-vol2: audit-teams vol2-abilities
	PYTHONPATH=. $(PYTHON) -m unittest tests.nds.test_vol2_balance tests.nds.test_campaign_snapshot tests.nds.test_vol2_gates -v

verify-docs:
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py --check
	PYTHONPATH=. $(PYTHON) tools/vol2/verify_docs.py

# ---- Strategy Guide & Client-Side Patcher PWA ----
build/nds/nds_map_render: tools/guide/nds_map_render.c
	@mkdir -p build/nds
	$(ARM_CC) -O3 -Wall -Wextra tools/guide/nds_map_render.c -o $@ -lz -lm

guide-maps: build/nds/nds_map_render
	@test -f "$(VOL2_ROM)" || (echo "ERROR: $(VOL2_ROM) not found. Run 'make vol2' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py

guide: build/nds/nds_map_render
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py
	@test -f "$(VOL2_ROM)" || (echo "ERROR: $(VOL2_ROM) not found. Run 'make vol2' first." && exit 1)
	@if [ ! -f build/guide_assets/maps/maps_manifest.json ] || [ tools/guide/render_all_maps.py -nt build/guide_assets/maps/maps_manifest.json ] || [ "$(VOL2_ROM)" -nt build/guide_assets/maps/maps_manifest.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py; \
	fi
	@if [ ! -f data/guide/rom_ani.bin ] || [ "$(VOL2_ROM)" -nt data/guide/rom_ani.bin ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_rom_ani.py; \
	fi
	PYTHONPATH=. $(PYTHON) tools/guide/build_full_guide.py
	PYTHONPATH=. $(PYTHON) tools/guide/export_guide_extras.py --rom "$(VOL2_ROM)"
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

guide-pages:
	PYTHONPATH=. $(PYTHON) tools/guide/export_web_data.py --unpack --web web
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

serve-pages: guide-pages
	@cd web && bun run preview --host 127.0.0.1 --port 4173

web-dev:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run dev

test-web:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run verify

audit-contrast:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run build
	@cd web && bunx playwright-core install chromium
	@cd web && bun run audit:contrast -- --only modal:tracker --themes dark,light

BASE_URL      ?= $(CIA_BASE_URL)
RELEASE_FLAGS ?= $(CIA_FLAGS)
PUBLIC_RELEASE_ENV := env -u BOUNDLESS_LOCAL_EXTENSION -u BOUNDLESS_LOCAL_3D_BGS -u LOCAL_FEATURES_MK LOCAL_3D_BGS=0 PUBLIC_RELEASE=1

release-pages:
	PYTHONPATH=. $(PYTHON) tools/release_cia.py --pages --chunk-mb 16 $(if $(BLACK2_ROM),--vanilla-rom "$(BLACK2_ROM)")

release-web:
	@test "$(LOCAL_3D_BGS)" != "1" || (echo "ERROR: Website delta releases must never use LOCAL_3D_BGS=1." && exit 1)
	$(PUBLIC_RELEASE_ENV) PYTHONPATH=. $(PYTHON) tools/release_cia.py $(if $(BLACK2_ROM),--vanilla-rom "$(BLACK2_ROM)") $(if $(BASE_URL),--base-url "$(BASE_URL)") $(RELEASE_FLAGS)

release-web-local:
	@test "$(LOCAL_3D_BGS)" != "1" || (echo "ERROR: Website delta releases must never use LOCAL_3D_BGS=1." && exit 1)
	$(PUBLIC_RELEASE_ENV) PYTHONPATH=. $(PYTHON) tools/release_cia.py $(if $(BLACK2_ROM),--vanilla-rom "$(BLACK2_ROM)") --stage-web-public $(RELEASE_FLAGS)

research-charts:
	@test -f research/romhack_analysis.sqlite || (echo "research-charts: missing research/romhack_analysis.sqlite" && exit 1)
	PYTHONPATH=. $(PYTHON) research/scripts/analyze_unbound_heartfelt.py

research-stats:
	@test -f research/romhack_analysis.sqlite || (echo "research-stats: missing research/romhack_analysis.sqlite" && exit 1)
	PYTHONPATH=. $(PYTHON) research/scripts/analyze_tracked_hacks.py
