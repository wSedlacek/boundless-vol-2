# bw2-boundless — Unified NDS Enhanced + Redux, Native New 3DS Port & Strategy Guide
SHELL := /bin/zsh
.DEFAULT_GOAL := help

PYTHON      ?= $(shell [ -x .venv/bin/python3 ] && echo .venv/bin/python3 || echo python3)
XDELTA3     ?= xdelta3
ARM_CC      ?= $(shell [ -x /usr/bin/clang ] && echo /usr/bin/clang || echo clang)
LLVM_SEARCH := $(shell for d in "" "$(HOME)/.swiftly/bin/" "/opt/homebrew/opt/llvm/bin/" "/usr/local/opt/llvm/bin/"; do \
	if command -v "$${d}ld.lld" >/dev/null 2>&1; then echo "$$d"; break; fi; done)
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
BB2_ROM               := roms/boundless_black2.nds
ENH_ROM               := roms/boundless_black2_enhanced.nds
ENH_NO3D_ROM          := roms/boundless_black2_enhanced_no3d.nds
REDUX_ROM             := build/nds/bb2_enhanced_redux.nds
REDUX_NO3D_ROM        := build/nds/bb2_enhanced_redux_no3d.nds
OUT_BB2_XDELTA        := build/release/boundless-black-2-v1.1.0-enhanced.xdelta
OUT_B2_XDELTA         := build/release/boundless-black-2-v1.1.0-enhanced-from-black2.xdelta
OUT_B2_NO3D_XDELTA    := build/release/boundless-black-2-v1.1.0-enhanced-no3d-from-black2.xdelta
OUT_REDUX_XDELTA      := build/release/boundless-black2-redux.xdelta
OUT_REDUX_NO3D_XDELTA := build/release/boundless-black2-redux-no3d.xdelta

CIA_TOOLS := $(CURDIR)/build/cia-tools
BANNER    ?= 3d
VARIANT   ?= boundless
PORT_ENV  := PYTHONPATH=.:tools/port

include nds/Makefile

.NOTPARALLEL:
.PHONY: help doctor setup bootstrap import-check check-patches update-upstream clean \
	base-roms rom rom-no3d redux redux-no3d dev release handoff verify verify-no3d verify-redux verify-redux-no3d \
	xdelta redux-xdelta redux-no3d-xdelta validate-redux audit-redux audit-items audit-design audit-progression refresh-progression \
	baseline sdk core game resident classic resident-debug boundless boundless-debug boundless-clean boundless-cia \
	boundless-status boundless-sync boundless-full resident-test cia-tools game-cia game-cia-validate repackage \
	ci-nds ci-3ds ci-core test-ci test test-3ds-host test-fast test-nds test-3ds test-parity test-battles test-redux test-banner test-web audit-contrast verify-docs \
	guide-maps guide guide-pages serve-pages web-dev release-cia release-cia-local release-web release-web-local research-charts research-stats

help:
	@echo "bw2-boundless (NDS Enhanced + Redux · Native New 3DS · Strategy Guide)"
	@echo "  Health & Setup:  doctor | setup | bootstrap | import-check | check-patches | clean"
	@echo "  NDS & Redux:     base-roms | payload | rom | redux | dev | release | verify | validate-redux | audit-redux"
	@echo "  Native 3DS:      game | classic | resident-debug | boundless | boundless-debug | boundless-cia | boundless-full | game-cia | repackage | cia-tools"
	@echo "  Tests & Parity:  ci-nds | ci-3ds | test | test-fast | test-nds | test-3ds | test-parity | test-battles | test-banner | test-web | verify-docs"
	@echo "  Guide & Release: guide | guide-maps | guide-pages | web-dev | serve-pages | release-cia | release-web"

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

# ---- NDS Layer 1 & Layer 2 Redux ----
base-roms:
	@mkdir -p roms
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found." && exit 1)
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(BB2_PATCH)" "$(BB2_ROM)"

rom: payload
	@test -f "$(BB2_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/build_patch.py

rom-no3d: payload
	@test -f "$(BB2_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/build_patch.py --no-3d-bgs --out "$(ENH_NO3D_ROM)"

redux: redux-abilities
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/redux/build_redux.py --base "$(ENH_ROM)" --out "$(REDUX_ROM)"

redux-no3d: redux-abilities
	@test -f "$(ENH_NO3D_ROM)" || (echo "ERROR: $(ENH_NO3D_ROM) not found. Run 'make rom-no3d' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/redux/build_redux.py --base "$(ENH_NO3D_ROM)" --out "$(REDUX_NO3D_ROM)"

dev: rom redux verify-redux handoff

release: rom verify xdelta redux-xdelta handoff

handoff:
	PYTHONPATH=. $(PYTHON) tools/nds/emit_handoff.py

verify:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py

verify-no3d:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py --no-3d-bgs --rom "$(ENH_NO3D_ROM)"

verify-redux: redux-abilities
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py --rom "$(REDUX_ROM)" --with-redux

verify-redux-no3d: redux-abilities
	@test -f "$(REDUX_NO3D_ROM)" || (echo "ERROR: $(REDUX_NO3D_ROM) not found. Run 'make redux-no3d' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/nds/verify_rom.py --rom "$(REDUX_NO3D_ROM)" --with-redux --no-3d-bgs

validate-redux:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py

audit-redux:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py --balance-report build/nds/redux_balance.json

audit-items:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py --item-report build/nds/redux_items.json

audit-design:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py --balance-report build/nds/redux_balance.json --item-report build/nds/redux_items.json
	PYTHONPATH=. $(PYTHON) tools/redux/audit_redux_design.py > build/nds/redux_design_audit.json.tmp
	mv build/nds/redux_design_audit.json.tmp build/nds/redux_design_audit.json

audit-progression: audit-redux
	PYTHONPATH=. $(PYTHON) tools/redux/redux_progression.py

refresh-progression:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py --refresh-progression --balance-report build/nds/redux_balance.json

xdelta:
	@mkdir -p build/release
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(BB2_ROM)" "$(ENH_ROM)" "$(OUT_BB2_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(BB2_ROM)" "$(OUT_BB2_XDELTA)" build/nds/_verify_bb2.nds
	@cmp -s "$(ENH_ROM)" build/nds/_verify_bb2.nds || (echo "ERROR: BB2 xdelta mismatch!" && rm -f build/nds/_verify_bb2.nds && exit 1)
	@rm -f build/nds/_verify_bb2.nds
	@if [ -f "$(BLACK2_ROM)" ]; then \
		$(XDELTA3) -f -e -9 -B 536870912 -s "$(BLACK2_ROM)" "$(ENH_ROM)" "$(OUT_B2_XDELTA)"; \
		$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(OUT_B2_XDELTA)" build/nds/_verify_b2.nds; \
		cmp -s "$(ENH_ROM)" build/nds/_verify_b2.nds || (echo "ERROR: Black 2 xdelta mismatch!" && rm -f build/nds/_verify_b2.nds && exit 1); \
		rm -f build/nds/_verify_b2.nds; \
	fi

redux-xdelta: redux
	@mkdir -p build/release
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(ENH_ROM)" "$(REDUX_ROM)" "$(OUT_REDUX_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(ENH_ROM)" "$(OUT_REDUX_XDELTA)" build/nds/_verify_redux.nds
	@cmp -s "$(REDUX_ROM)" build/nds/_verify_redux.nds || (echo "ERROR: Redux xdelta mismatch!" && rm -f build/nds/_verify_redux.nds && exit 1)
	@rm -f build/nds/_verify_redux.nds
	@$(MAKE) PYTHON="$(PYTHON)" verify-redux

redux-no3d-xdelta: redux-no3d
	@mkdir -p build/release
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found." && exit 1)
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(BLACK2_ROM)" "$(ENH_NO3D_ROM)" "$(OUT_B2_NO3D_XDELTA)"
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(ENH_NO3D_ROM)" "$(REDUX_NO3D_ROM)" "$(OUT_REDUX_NO3D_XDELTA)"
	@$(MAKE) PYTHON="$(PYTHON)" verify-redux-no3d

# ---- Native New 3DS Engine & CIA Packaging ----
baseline:
	$(PORT_ENV) python3 tools/port/build_baseline.py --game both

sdk:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage sdk

core:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage core

game resident:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage resident

classic:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage app

resident-debug:
	$(PORT_ENV) python3 tools/port/build_sdk.py --game both --stage resident --debug

boundless:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2

boundless-debug:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2 --debug

boundless-clean:
	$(PORT_ENV) python3 tools/port/build_sdk.py --compat boundless-b2 --clean

boundless-status:
	$(PORT_ENV) python3 tools/port/boundless_bridge.py status $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)")

boundless-sync:
	$(PORT_ENV) python3 tools/port/boundless_bridge.py sync --rebuild-elf $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)") $(SYNC_FLAGS)

boundless-full:
	$(PORT_ENV) python3 tools/port/boundless_bridge.py sync --build-nds --rebuild-elf $(if $(BOUNDLESS_VARIANT),--variant "$(BOUNDLESS_VARIANT)") $(SYNC_FLAGS)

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
		$(if $(ELF),--elf "$(ELF)") --banner $(BANNER)

repackage:
	$(PORT_ENV) python3 tools/port/build_cia.py --repackage $(VARIANT)

boundless-cia: boundless
	$(PORT_ENV) python3 tools/port/build_cia.py --repackage boundless

# ---- Testing, CI & Parity ----
ci-nds:
	$(ARM_CC) $(NDS_CFLAGS) -fsyntax-only nds/payload/*.c nds/overlays/*.c shared/*.c
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.nds.test_battle_ai_policy tests.nds.test_redux_abilities tests.nds.test_ow_temperament \
		tests.nds.test_local_extensions tests.nds.test_layer1_backports tests.nds.test_guide_chronology \
		tests.nds.test_campaign_snapshot tests.nds.test_json tests.nds.test_analyze_tracked_hacks

ci-core: ci-nds

ci-3ds:
	$(PORT_ENV) python3 -m unittest -v \
		tests.port.test_build_baseline tests.port.test_build_policy tests.port.test_import_ezequiel \
		tests.port.test_pack_cache_budget tests.port.test_save_abi_layout tests.port.test_save_image \
		tests.port.test_redux_ai_policy tests.port.test_replay_clock tests.port.test_replay_frames \
		tests.port.test_rom_hack_recipe tests.port.test_release_safety
	$(PORT_ENV) python3 tools/port/build_cia.py --validate-only

test-ci: ci-3ds

test-3ds-host:
	$(PORT_ENV) python3 -m unittest discover -s tests/port -p 'test_*.py' -v
	$(PORT_ENV) python3 tools/port/test_pack.py
	$(PORT_ENV) python3 tools/port/build_cia.py --validate-only

test: ci-nds test-3ds-host

test-banner:
	$(PORT_ENV) python3 -m unittest tests.port.test_banner_harness -v
	@if [ -f build/cia-variants/boundless-b2-cascade/boundless-b2-cascade.bnr ]; then \
		$(PORT_ENV) python3 tools/port/banner3d/harness.py --bnr build/cia-variants/boundless-b2-cascade/boundless-b2-cascade.bnr --azahar-probe; \
	else \
		echo "test-banner: no staged banner/pack; unit tests only"; \
	fi

test-fast:
	PYTHONPATH=. $(PYTHON) tools/redux/validate_redux.py
	PYTHONPATH=. $(PYTHON) tools/redux/verify_docs.py
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.nds.test_redux_balance tests.nds.test_battle_ai_policy tests.nds.test_redux_abilities \
		tests.nds.test_redux_gates.TestReduxGates.test_01_clean_baseline_and_docs_pass \
		tests.nds.test_redux_gates.TestReduxGates.test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks \
		tests.nds.test_redux_gates.TestReduxGates.test_41_cameo_held_mega_stones_ether_and_c_payload_sync \
		tests.nds.test_redux_gates.TestReduxGates.test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks \
		tests.nds.test_redux_gates.TestReduxGates.test_43_distinct_dungeon_land_pools_and_johto_stage_reachability \
		tests.nds.test_redux_gates.TestReduxGates.test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp

test-nds:
	PYTHONPATH=. $(PYTHON) tools/nds/nds_harness.py run --tag smoke

test-3ds:
	$(PORT_ENV) python3 tools/port/replay_harness.py run --tag smoke

test-parity:
	PYTHONPATH=. $(PYTHON) tools/parity_test.py run all

test-battles:
	PYTHONPATH=. $(PYTHON) tools/nds/battle_lab.py run all $(BATTLE_FLAGS)

test-redux: redux-abilities
	PYTHONPATH=. $(PYTHON) -m unittest tests.nds.test_redux_balance tests.nds.test_campaign_snapshot tests.nds.test_redux_gates -v

verify-docs:
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py --check
	PYTHONPATH=. $(PYTHON) tools/redux/verify_docs.py

# ---- Strategy Guide & Client-Side Patcher PWA ----
build/nds/nds_map_render: tools/guide/nds_map_render.c
	@mkdir -p build/nds
	$(ARM_CC) -O3 -Wall -Wextra tools/guide/nds_map_render.c -o $@ -lz -lm

guide-maps: build/nds/nds_map_render
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py

guide: build/nds/nds_map_render
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	@if [ ! -f build/guide_assets/maps/maps_manifest.json ] || [ tools/guide/render_all_maps.py -nt build/guide_assets/maps/maps_manifest.json ] || [ "$(REDUX_ROM)" -nt build/guide_assets/maps/maps_manifest.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py; \
	fi
	@if [ ! -f data/guide/rom_ani.bin ] || [ "$(REDUX_ROM)" -nt data/guide/rom_ani.bin ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_rom_ani.py; \
	fi
	PYTHONPATH=. $(PYTHON) tools/guide/build_full_guide.py
	PYTHONPATH=. $(PYTHON) tools/guide/export_guide_extras.py --rom "$(REDUX_ROM)"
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

CIA_BASE_URL ?=
CIA_FLAGS    ?=

release-cia:
	PYTHONPATH=. $(PYTHON) tools/release_cia.py --vanilla-rom "$(BLACK2_ROM)" $(if $(CIA_BASE_URL),--base-url "$(CIA_BASE_URL)") --include-nds --include-vanilla-cia $(CIA_FLAGS)

release-cia-local:
	PYTHONPATH=. $(PYTHON) tools/release_cia.py --vanilla-rom "$(BLACK2_ROM)" --include-nds --include-vanilla-cia --stage-web-public $(CIA_FLAGS)

release-web:
	PYTHONPATH=. $(PYTHON) tools/release_cia.py --nds-only --vanilla-rom "$(BLACK2_ROM)" $(if $(CIA_BASE_URL),--base-url "$(CIA_BASE_URL)") $(CIA_FLAGS)

release-web-local:
	PYTHONPATH=. $(PYTHON) tools/release_cia.py --nds-only --vanilla-rom "$(BLACK2_ROM)" --stage-web-public $(CIA_FLAGS)

research-charts:
	@test -f research/romhack_analysis.sqlite || (echo "research-charts: missing research/romhack_analysis.sqlite" && exit 1)
	PYTHONPATH=. $(PYTHON) research/scripts/analyze_unbound_heartfelt.py

research-stats:
	@test -f research/romhack_analysis.sqlite || (echo "research-stats: missing research/romhack_analysis.sqlite" && exit 1)
	PYTHONPATH=. $(PYTHON) research/scripts/analyze_tracked_hacks.py
