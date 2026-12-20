# Boundless Black 2 Enhanced — Unified Build Pipeline
SHELL := /bin/zsh

PYTHON      ?= .venv/bin/python3
XDELTA3     ?= xdelta3
ARM_CC      ?= $(shell [ -x /usr/bin/clang ] && echo /usr/bin/clang || echo clang)

# Auto-detect LLVM linker/binutils (PATH, then ~/.swiftly/bin, then Homebrew llvm)
LLVM_SEARCH := $(shell for d in "" "$(HOME)/.swiftly/bin/" "/opt/homebrew/opt/llvm/bin/" "/usr/local/opt/llvm/bin/"; do \
	if command -v "$${d}ld.lld" >/dev/null 2>&1; then echo "$$d"; break; fi; done)
ARM_LD      ?= $(LLVM_SEARCH)ld.lld
ARM_OBJCOPY ?= $(LLVM_SEARCH)llvm-objcopy
LLVM_NM     ?= $(LLVM_SEARCH)llvm-nm

# Auto-detect local clean vanilla ROMs (prefer repo-local roms/ & patches/local/, including main checkout when in a linked worktree, then ~/ROMS)
MAIN_REPO   := $(shell d=$$(git rev-parse --git-common-dir 2>/dev/null); if [ "$$d" = ".git" ]; then pwd; elif [ -n "$$d" ]; then dirname "$$d"; fi)
BLACK2_ROM  ?= $(shell for p in \
	"roms/Pokémon Black 2 (USA, Europe).nds" \
	"roms/Pokémon Black 2 (USA, Europe).nds" \
	"roms/black2.nds" \
	"$(MAIN_REPO)/roms/Pokémon Black 2 (USA, Europe).nds" \
	"$(MAIN_REPO)/roms/Pokémon Black 2 (USA, Europe).nds" \
	"$(MAIN_REPO)/roms/black2.nds" \
	"$(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds" \
	"$(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds"; do \
	[ -f "$$p" ] && echo "$$p" && break; done)
WHITE2_ROM  ?= $(shell for p in \
	"roms/Pokémon White 2 (USA, Europe).nds" \
	"roms/Pokémon White 2 (USA, Europe).nds" \
	"roms/white2.nds" \
	"$(MAIN_REPO)/roms/Pokémon White 2 (USA, Europe).nds" \
	"$(MAIN_REPO)/roms/Pokémon White 2 (USA, Europe).nds" \
	"$(MAIN_REPO)/roms/white2.nds" \
	"$(HOME)/ROMS/Pokémon/NDS/Pokémon White 2 (USA, Europe).nds" \
	"$(HOME)/ROMS/Pokémon/NDS/Pokémon White 2 (USA, Europe).nds"; do \
	[ -f "$$p" ] && echo "$$p" && break; done)

BB2_PATCH   := patches/upstream/boundless-black-2-v1.1.0.xdelta
BB2_ROM        := roms/boundless_black2.nds
ENH_ROM        := roms/boundless_black2_enhanced.nds
ENH_NO3D_ROM   := roms/boundless_black2_enhanced_no3d.nds
REDUX_ROM      := build/bb2_enhanced_redux.nds
REDUX_NO3D_ROM := build/bb2_enhanced_redux_no3d.nds

OUT_BB2_XDELTA        := output/boundless-black-2-v1.1.0-enhanced.xdelta
OUT_B2_XDELTA         := output/boundless-black-2-v1.1.0-enhanced-from-black2.xdelta
OUT_B2_NO3D_XDELTA    := output/boundless-black-2-v1.1.0-enhanced-no3d-from-black2.xdelta
OUT_REDUX_XDELTA      := output/boundless-black2-redux.xdelta
OUT_REDUX_NO3D_XDELTA := output/boundless-black2-redux-no3d.xdelta

CFLAGS         := -target armv5te-none-eabi -mthumb -march=armv5te -Os -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra
PAYLOAD_CFLAGS := -target armv5te-none-eabi -mthumb -march=armv5te -Oz -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra -flto

.NOTPARALLEL:
.PHONY: all dev release handoff doctor 3ds-sync test-nds test-battles test-redux ci-core test-fast test-web audit-contrast verify-docs prune-stale setup base-roms payload rom rom-no3d verify verify-no3d verify-redux verify-redux-no3d xdelta validate-redux redux redux-abilities redux-no3d redux-xdelta redux-no3d-xdelta guide-maps guide guide-pages serve-pages web-dev release-cia release-cia-local release-web release-web-local check-patches update-upstream research-charts research-stats clean help

help:
	@echo "bw2-boundless (Boundless Black 2 Enhanced + Redux) — Targets:"
	@echo "  make doctor           Check toolchain, vanilla ROMs, handoff contract, libretro core, and bw2-3ds link"
	@echo "  make research-charts  Regenerate Unbound/Heartfelt HTML + JSON + stats MD (needs local sqlite)"
	@echo "  make research-stats   Regenerate tracked_hacks_stats.json (needs local sqlite)"
	@echo "  make setup            Create .venv and install Python dependencies (ndspy, capstone, pillow)"
	@echo "  make base-roms        Generate roms/boundless_black2.nds from vanilla ROMs"
	@echo "  make dev              Fast dev iteration: payload -> rom -> redux -> verify-redux -> handoff (no slow -9 xdelta)"
	@echo "  make release          Full release build: Layer 1 (incl. built-in Nuzlocke) + Redux + round-trip xdeltas + handoff"
	@echo "  make handoff          Emit/refresh output/handoff.json build contract for bw2-3ds (cached, <50ms)"
	@echo "  make 3ds-sync         Sync latest output/handoff.json into sibling bw2-3ds and rebuild CIA/RomFS"
	@echo "  make test-nds         Run declarative headless NDS smoke suite (tools/nds_harness.py)"
	@echo "  make test-battles     Run parallel headless battle suite with live RAM telemetry (tools/battle_lab.py)"
	@echo "  make test-redux       Run full Redux doctrine & ROM gate test suite (tests/test_redux_gates.py)"
	@echo "  make ci-core          Check ARM C, JSON and ROM-free unit tests"
	@echo "  make test-fast        Run fast validation + docs parity + targeted Redux gates"
	@echo "  make test-web         Run Svelte 5 Strategy Guide unit tests (Vite+ and Bun)"
	@echo "  make audit-contrast   Build the guide PWA and smoke-test WCAG contrast (tracker modal)"
	@echo "  make verify-docs      Verify single-source documentation parity across README and docs/"
	@echo "  make payload          Compile per-feature ARM9/overlay C & asm -> build/{payload,ov140_ext,pokedex_ext,dexnav_app,dexnav_panel}.bin"
	@echo "  make rom              Build Layer 1 Base Enhanced ROM (roms/boundless_black2_enhanced.nds, incl. opt-in Nuzlocke)"
	@echo "  make rom-no3d         Build Layer 1 Base Enhanced ROM with native battle backgrounds (roms/boundless_black2_enhanced_no3d.nds)"
	@echo "  make verify           Run exhaustive verification on Layer 1 Base ROM"
	@echo "  make verify-no3d      Run exhaustive verification on Layer 1 No-3D Base ROM"
	@echo "  make xdelta           Build & round-trip verify Layer 1 Base .xdelta patches"
	@echo "  make audit-design     Check the compiled ROM against the preparation and item reports"
	@echo "  make audit-items      Write build/redux_items.json and fail on any unresolved source"
	@echo "  make audit-progression  Check gym seasons, caps, move windows and rewards against the guide"
	@echo "  make refresh-progression  Regenerate planner data after reviewed balance changes"
	@echo "  make audit-redux      Write detailed balance findings to build/redux_balance.json"
	@echo "  make validate-redux   Run 25-Law Doctrine validator against data/redux/*.json"
	@echo "  make redux            Compile Layer 2 Optional Redux ROM (build/bb2_enhanced_redux.nds)"
	@echo "  make redux-no3d       Compile Layer 2 Optional Redux No-3D ROM (build/bb2_enhanced_redux_no3d.nds)"
	@echo "  make verify-redux     Verify all 29 Redux NARCs (incl. byte-exact a/0/0/2 Mega/Regional Pokédex & trainer reward dialogue, a/0/1/2 Challenge offsets, a/0/2/4 117 prices, a/0/6/5[1017] 128 Megas, a/0/8/9 & a/0/9/0 trainer dialogue tables, a/1/2/4 164 egg moves, a/1/6/3 35 trades, TML1, 20 Grottos, 57 boss overrides, Pokédex Habitats & Areas)"
	@echo "  make verify-redux-no3d Verify all 29 Redux NARCs on the No-3D Redux ROM"
	@echo "  make redux-xdelta     Emit, verify-redux & round-trip verify Layer 2 Redux .xdelta patch"
	@echo "  make redux-no3d-xdelta Emit, verify-redux-no3d & round-trip verify No-3D Enhanced + Redux .xdelta patches"
	@echo "  make guide-maps       Compile 3D DS map renderer and render all route/city/dungeon atlas maps"
	@echo "  make guide            Unified build: extract ROM data/maps/animations -> docs/redux/guide_assets.zip & build Svelte 5 PWA (web/dist/)"
	@echo "  make guide-pages      Unpack committed ROM snapshot & build Svelte 5 PWA with Bun (no .nds ROM required)"
	@echo "  make serve-pages      Build & preview the production Svelte 5 PWA locally on http://127.0.0.1:4173"
	@echo "  make web-dev          Start Vite HMR dev server for editing Svelte/CSS/TS live (http://localhost:5173)"
	@echo "  make release-cia      Build NDS & 3DS CIA web patches from clean Black 2"
	@echo "  make release-cia-local Same as release-cia + stages local chunks in web/public/patcher/releases/ for instant preview"
	@echo "  make release-web      Build NDS ROM web patches from clean Black 2"
	@echo "  make release-web-local Same as release-web + stages local chunks in web/public/patcher/releases/ for instant preview"
	@echo "  make check-patches    Verify all tracked base patches & submodules against patches/manifest.json"
	@echo "  make update-upstream  Fetch latest upstream git submodules (Collection + OST) and report changes"
	@echo "  make prune-stale      Remove stale v1.0.x ROM/xdelta leftovers under build/ and output/"
	@echo "  make all              Run payload -> rom -> verify -> xdelta -> handoff"
	@echo "  make clean            Remove build/ and output/ (preserves roms/)"

all: payload rom verify xdelta handoff

dev: payload rom redux verify-redux handoff

release: all validate-redux redux-xdelta handoff

handoff:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	PYTHONPATH=. "$$PY" tools/emit_handoff.py $(if $(BLACK2_ROM),--vanilla-rom "$(BLACK2_ROM)")

doctor:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	PYTHONPATH=. "$$PY" tools/doctor.py

test-nds:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	PYTHONPATH=. "$$PY" tools/nds_harness.py run --tag smoke

test-battles:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	PYTHONPATH=. "$$PY" tools/battle_lab.py run all $(BATTLE_FLAGS)

prune-stale:
	@rm -f output/boundless-black-2-v1.0.*.xdelta build/bb2_v10_*.nds
	@echo "Pruned stale v1.0.x artifacts."

setup:
	@python3 -m venv .venv
	@.venv/bin/pip install --upgrade pip
	@.venv/bin/pip install -r requirements.txt
	@echo "Checking required CLI tools..."
	@command -v $(XDELTA3) >/dev/null || (echo "ERROR: xdelta3 not found (brew install xdelta)" && exit 1)
	@command -v $(ARM_CC) >/dev/null || (echo "ERROR: clang not found" && exit 1)
	@command -v $(ARM_LD) >/dev/null || (echo "ERROR: ld.lld not found (install llvm or swiftly)" && exit 1)
	@command -v $(ARM_OBJCOPY) >/dev/null || (echo "ERROR: llvm-objcopy not found" && exit 1)
	@command -v $(LLVM_NM) >/dev/null || (echo "ERROR: llvm-nm not found" && exit 1)
	@echo "Setup complete! Toolchain: ARM_CC=$(ARM_CC), ARM_LD=$(ARM_LD), ARM_OBJCOPY=$(ARM_OBJCOPY), LLVM_NM=$(LLVM_NM)"

base-roms:
	@mkdir -p roms
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found at: $(BLACK2_ROM)" && echo "Place it in roms/ or pass BLACK2_ROM=/path/to/Black2.nds" && exit 1)
	@echo "Patching clean Black 2 -> $(BB2_ROM)..."
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(BB2_PATCH)" "$(BB2_ROM)"
	@echo "Base ROMs generated successfully."

-include $(LOCAL_FEATURES_MK)

PAYLOAD_OBJS := $(EXTRA_PAYLOAD_OBJS) \
	build/trampolines.o \
	build/battle_scan.o \
	build/party_rename.o \
	build/difficulty_rules.o \
	build/overworld_qol.o \
	build/quick_save.o \
	build/bag_autosort.o \
	build/ui_themes.o \
	build/mega_pokedex.o \
	build/stability_fixes.o \
	build/battle_ai_policy.o \
	build/battle_ai.o \
	build/battle_info.o \
	build/capture_swap.o \
	build/bw1_trainers.o \
	build/item_restore.o

build/battle_scan.o build/party_rename.o: build/%.o: src/%.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/difficulty_rules.o: src/difficulty_rules.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/overworld_qol.o: src/overworld_qol.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/quick_save.o: src/quick_save.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/bag_autosort.o: src/bag_autosort.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/ui_themes.o: src/ui_themes.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/mega_pokedex.o: src/mega_pokedex.c src/bw2_addrs.h src/mega_dex_table.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/stability_fixes.o: src/stability_fixes.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/battle_ai_policy.o: src/battle_ai_policy.c src/battle_ai_policy.h src/battle_ai_strategy.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/battle_ai.o: src/battle_ai.c src/battle_ai_policy.h src/battle_ai_strategy.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/battle_info.o: src/battle_info.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/capture_swap.o: src/capture_swap.c
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/bw1_trainers.o: src/bw1_trainers.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/item_restore.o: src/item_restore.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/trampolines.o: src/trampolines.s
	@mkdir -p build
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

.PHONY: force-payload-link
force-payload-link:

build/payload.elf: $(PAYLOAD_OBJS) src/linker.ld force-payload-link
	$(ARM_LD) -T src/linker.ld $(PAYLOAD_OBJS) -o $@
	@python3 -c 'import os,pathlib; pathlib.Path("build/payload-extension.txt").write_text(os.environ.get("BOUNDLESS_LOCAL_EXTENSION", ""))'

build/payload.bin: build/payload.elf
	$(ARM_OBJCOPY) -O binary --only-section=.ai_vm $< build/ai_vm.bin
	$(ARM_OBJCOPY) -O binary --remove-section=.ai_vm $< $@
	@ls -lh $@

build/ov140_trampolines.o: src/ov140_trampolines.s
	@mkdir -p build
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

build/ov140_options.o: src/ov140_options.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c $< -o $@

build/ov140_ext.elf: build/ov140_trampolines.o build/ov140_options.o src/ov140_linker.ld
	$(ARM_LD) -T src/ov140_linker.ld build/ov140_trampolines.o build/ov140_options.o -o $@

build/ov140_ext.bin: build/ov140_ext.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

build/pokedex_trampolines.o: src/pokedex_trampolines.s
	@mkdir -p build
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c src/pokedex_trampolines.s -o $@

build/pokedex_strategy.o: src/pokedex_strategy.c
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c src/pokedex_strategy.c -o $@

build/pokedex_ext.elf: build/pokedex_trampolines.o build/pokedex_strategy.o src/pokedex_linker.ld
	$(ARM_LD) -T src/pokedex_linker.ld build/pokedex_trampolines.o build/pokedex_strategy.o -o $@

build/pokedex_ext.bin: build/pokedex_ext.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

build/dexnav_app.o: src/dexnav_app.c src/dexnav_common.h src/dexnav_egg_table.h src/mega_dex_table.h
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c src/dexnav_app.c -o $@

build/dexnav_app.elf: build/dexnav_app.o src/dexnav_app.ld
	$(ARM_LD) -e dxnv_init -T src/dexnav_app.ld build/dexnav_app.o -o $@

build/dexnav_app.bin: build/dexnav_app.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

build/dexnav_panel.o: src/dexnav_panel.c src/dexnav_common.h
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c src/dexnav_panel.c -o $@

build/dexnav_panel.elf: build/dexnav_panel.o src/dexnav_panel.ld
	$(ARM_LD) -e dxnp_init -T src/dexnav_panel.ld build/dexnav_panel.o -o $@

build/dexnav_panel.bin: build/dexnav_panel.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

payload: build/payload.bin build/ov140_ext.bin build/pokedex_ext.bin build/dexnav_app.bin build/dexnav_panel.bin

rom: payload
	@test -f "$(BB2_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/build_patch.py

rom-no3d: payload
	@test -f "$(BB2_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/build_patch.py --no-3d-bgs --out "$(ENH_NO3D_ROM)"

verify:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py

verify-no3d:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py --no-3d-bgs --rom "$(ENH_NO3D_ROM)"

build/redux_abilities.o: src/redux_abilities.c src/redux_abilities.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/redux_abilities_native.o: src/redux_abilities_native.c src/redux_abilities.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/redux_abilities.elf: build/redux_abilities.o build/redux_abilities_native.o src/redux_abilities.ld
	$(ARM_LD) -T src/redux_abilities.ld build/redux_abilities.o build/redux_abilities_native.o -o $@

build/redux_abilities.bin: build/redux_abilities.elf
	$(ARM_OBJCOPY) -O binary $< $@

.PHONY: redux-abilities
redux-abilities: build/redux_abilities.bin

.PHONY: audit-redux audit-items audit-design
audit-design:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py --balance-report build/redux_balance.json --item-report build/redux_items.json
	PYTHONPATH=. $(PYTHON) tools/audit_redux_design.py > build/redux_design_audit.json.tmp
	mv build/redux_design_audit.json.tmp build/redux_design_audit.json

audit-items:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py --item-report build/redux_items.json

.PHONY: audit-progression refresh-progression
refresh-progression:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py --refresh-progression --balance-report build/redux_balance.json

audit-progression: audit-redux
	PYTHONPATH=. $(PYTHON) tools/redux_progression.py

audit-redux:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py --balance-report build/redux_balance.json

validate-redux:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py

verify-docs:
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py --check
	PYTHONPATH=. $(PYTHON) tools/verify_docs.py

test-redux: redux-abilities
	PYTHONPATH=. $(PYTHON) -m unittest tests/test_redux_balance.py tests/test_campaign_snapshot.py tests/test_redux_gates.py -v

test-web:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
		"$$PY" tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run check && bun run test:rules && bun run test:bun && bun run test

# Headless contrast smoke (Progress Tracker modal). Full page audit: cd web && bun run audit:contrast
audit-contrast:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
		"$$PY" tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run build
	@cd web && bunx playwright-core install chromium
	@cd web && bun run audit:contrast -- --only modal:tracker --themes dark,light

ci-core:
	$(ARM_CC) $(CFLAGS) -fsyntax-only src/*.c
	$(PYTHON) -m unittest -v tests.test_battle_ai_policy tests.test_redux_abilities tests.test_ow_temperament \
		tests.test_local_extensions tests.test_layer1_backports tests.test_guide_chronology tests.test_campaign_snapshot tests.test_json research.test_analyze_tracked_hacks

test-fast:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py
	PYTHONPATH=. $(PYTHON) tools/verify_docs.py
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.test_redux_balance \
		tests.test_battle_ai_policy \
		tests.test_redux_abilities \
		tests.test_redux_gates.TestReduxGates.test_01_clean_baseline_and_docs_pass \
		tests.test_redux_gates.TestReduxGates.test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks \
		tests.test_redux_gates.TestReduxGates.test_41_cameo_held_mega_stones_ether_and_c_payload_sync \
		tests.test_redux_gates.TestReduxGates.test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks \
		tests.test_redux_gates.TestReduxGates.test_43_distinct_dungeon_land_pools_and_johto_stage_reachability \
		tests.test_redux_gates.TestReduxGates.test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp

redux: redux-abilities
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/build_redux.py --base "$(ENH_ROM)" --out "$(REDUX_ROM)"

redux-no3d: redux-abilities
	@test -f "$(ENH_NO3D_ROM)" || (echo "ERROR: $(ENH_NO3D_ROM) not found. Run 'make rom-no3d' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/build_redux.py --base "$(ENH_NO3D_ROM)" --out "$(REDUX_NO3D_ROM)"

verify-redux: redux-abilities
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py --rom "$(REDUX_ROM)" --with-redux

verify-redux-no3d: redux-abilities
	@test -f "$(REDUX_NO3D_ROM)" || (echo "ERROR: $(REDUX_NO3D_ROM) not found. Run 'make redux-no3d' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py --rom "$(REDUX_NO3D_ROM)" --with-redux --no-3d-bgs

redux-no3d-xdelta: redux-no3d
	@mkdir -p output
	@echo "Generating Layer 1 No-3D delta from clean Black 2..."
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found at: $(BLACK2_ROM)" && exit 1)
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(BLACK2_ROM)" "$(ENH_NO3D_ROM)" "$(OUT_B2_NO3D_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(OUT_B2_NO3D_XDELTA)" build/_verify_b2_no3d.nds
	@cmp -s "$(ENH_NO3D_ROM)" build/_verify_b2_no3d.nds || (echo "ERROR: Black 2 No-3D xdelta round-trip mismatch!" && rm -f build/_verify_b2_no3d.nds && exit 1)
	@rm -f build/_verify_b2_no3d.nds
	@echo "Generating Layer 2 No-3D Redux delta on top of Layer 1 No-3D Base Enhanced..."
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(ENH_NO3D_ROM)" "$(REDUX_NO3D_ROM)" "$(OUT_REDUX_NO3D_XDELTA)"
	$(XDELTA3) -f -d -B 536870912 -s "$(ENH_NO3D_ROM)" "$(OUT_REDUX_NO3D_XDELTA)" build/_verify_redux_no3d.nds
	@cmp -s "$(REDUX_NO3D_ROM)" build/_verify_redux_no3d.nds || (echo "ERROR: No-3D Redux xdelta round-trip mismatch!" && rm -f build/_verify_redux_no3d.nds && exit 1)
	@rm -f build/_verify_redux_no3d.nds
	@$(MAKE) PYTHON="$(PYTHON)" verify-redux-no3d
	@ls -lh "$(OUT_B2_NO3D_XDELTA)" "$(OUT_REDUX_NO3D_XDELTA)"

redux-xdelta: redux
	@mkdir -p output
	@echo "Generating Layer 2 Optional Redux delta on top of Layer 1 Base Enhanced..."
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(ENH_ROM)" "$(REDUX_ROM)" "$(OUT_REDUX_XDELTA)"
	@echo "Round-trip verifying $(OUT_REDUX_XDELTA)..."
	$(XDELTA3) -f -d -B 536870912 -s "$(ENH_ROM)" "$(OUT_REDUX_XDELTA)" build/_verify_redux.nds
	@cmp -s "$(REDUX_ROM)" build/_verify_redux.nds || (echo "ERROR: Redux xdelta round-trip mismatch!" && rm -f build/_verify_redux.nds && exit 1)
	@rm -f build/_verify_redux.nds
	@$(MAKE) PYTHON="$(PYTHON)" verify-redux
	@ls -lh "$(OUT_REDUX_XDELTA)"

xdelta:
	@mkdir -p output
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	@echo "Generating delta on top of Boundless Black 2 v1.1.0..."
	$(XDELTA3) -f -e -9 -B 536870912 -s "$(BB2_ROM)" "$(ENH_ROM)" "$(OUT_BB2_XDELTA)"
	@echo "Round-trip verifying $(OUT_BB2_XDELTA)..."
	$(XDELTA3) -f -d -B 536870912 -s "$(BB2_ROM)" "$(OUT_BB2_XDELTA)" build/_verify_bb2.nds
	@cmp -s "$(ENH_ROM)" build/_verify_bb2.nds || (echo "ERROR: BB2 xdelta round-trip mismatch!" && rm -f build/_verify_bb2.nds && exit 1)
	@rm -f build/_verify_bb2.nds
	@if [ -f "$(BLACK2_ROM)" ]; then \
		echo "Generating all-in-one delta on top of clean Pokémon Black 2..."; \
		$(XDELTA3) -f -e -9 -B 536870912 -s "$(BLACK2_ROM)" "$(ENH_ROM)" "$(OUT_B2_XDELTA)"; \
		echo "Round-trip verifying $(OUT_B2_XDELTA)..."; \
		$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(OUT_B2_XDELTA)" build/_verify_b2.nds; \
		cmp -s "$(ENH_ROM)" build/_verify_b2.nds || (echo "ERROR: Black 2 xdelta round-trip mismatch!" && rm -f build/_verify_b2.nds && exit 1); \
		rm -f build/_verify_b2.nds; \
	else \
		echo "Skipping clean-Black-2 xdelta (BLACK2_ROM not found at $(BLACK2_ROM))."; \
	fi
	@ls -lh output/*.xdelta

build/nds_map_render: tools/guide/nds_map_render.c
	@mkdir -p build
	$(ARM_CC) -O3 -Wall -Wextra tools/guide/nds_map_render.c -o $@ -lz -lm

guide-maps: build/nds_map_render
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py

guide: build/nds_map_render
	PYTHONPATH=. $(PYTHON) tools/guide/methodology_data.py
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	@if [ ! -f build/guide_assets/maps/maps_manifest.json ] || [ tools/guide/render_all_maps.py -nt build/guide_assets/maps/maps_manifest.json ] || [ "$(REDUX_ROM)" -nt build/guide_assets/maps/maps_manifest.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py; \
	fi
	@if [ ! -f docs/redux/rom_ani.bin ] || [ "$(REDUX_ROM)" -nt docs/redux/rom_ani.bin ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_rom_ani.py; \
	fi
	PYTHONPATH=. $(PYTHON) tools/guide/build_full_guide.py
	PYTHONPATH=. $(PYTHON) tools/guide/export_guide_extras.py --rom "$(REDUX_ROM)"
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

guide-pages:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/guide/export_web_data.py --unpack --web web
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

serve-pages: guide-pages
	@echo "Serving Svelte 5 PWA production bundle at http://127.0.0.1:4173/ (Ctrl+C to stop)"
	@cd web && bun run preview --host 127.0.0.1 --port 4173

web-dev:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
		"$$PY" tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run dev

# End-to-end release: build latest Enhanced + Redux patches -> plug into bw2-3ds -> build .cia -> diff vs vanilla Black 2 -> stage web patcher manifest
BW2_3DS_DIR   ?= $(POKEBW3DS_DIR)
POKEBW3DS_DIR ?=
CIA_BASE_URL  ?=
CIA_FLAGS     ?=
SYNC_FLAGS    ?=

3ds-sync: handoff
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	REPO_3DS="$$(PYTHONPATH=. "$$PY" -c 'import sys; from tools.workspace import require_bw2_3ds; print(require_bw2_3ds(sys.argv[1] or None))' "$(BW2_3DS_DIR)")"; \
	echo "Syncing output/handoff.json -> $$REPO_3DS ..."; \
	python3 "$$REPO_3DS/tools/boundless_bridge.py" sync --boundless-repo "$(CURDIR)" $(SYNC_FLAGS)

release-cia:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/release_cia.py \
		$(if $(BW2_3DS_DIR),--bw2-3ds "$(BW2_3DS_DIR)") \
		--vanilla-rom "$(BLACK2_ROM)" \
		$(if $(CIA_BASE_URL),--base-url "$(CIA_BASE_URL)") \
		--include-nds \
		--include-vanilla-cia \
		$(CIA_FLAGS)

# Same pipeline, plus stages the chunked .vcdiff.gz files directly into web/public/patcher/releases/ (gitignored) for immediate local browser testing via `make serve-pages`
release-cia-local:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/release_cia.py \
		$(if $(BW2_3DS_DIR),--bw2-3ds "$(BW2_3DS_DIR)") \
		--vanilla-rom "$(BLACK2_ROM)" \
		--include-nds \
		--include-vanilla-cia \
		--stage-web-public \
		$(CIA_FLAGS)

release-web:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/release_cia.py \
		--nds-only \
		--vanilla-rom "$(BLACK2_ROM)" \
		$(if $(CIA_BASE_URL),--base-url "$(CIA_BASE_URL)") \
		$(CIA_FLAGS)

release-web-local:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/release_cia.py \
		--nds-only \
		--vanilla-rom "$(BLACK2_ROM)" \
		--stage-web-public \
		$(CIA_FLAGS)

check-patches:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --check

update-upstream:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --pull

# Research analyzers write under docs/legacy_research/ (gitignored sqlite required).
research-charts:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	if [ ! -f research/romhack_analysis.sqlite ]; then \
		echo "research-charts: missing research/romhack_analysis.sqlite — run UH ingest first"; exit 1; \
	fi; \
	PYTHONPATH=. "$$PY" research/analyze_unbound_heartfelt.py

research-stats:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	if [ ! -f research/romhack_analysis.sqlite ]; then \
		echo "research-stats: missing research/romhack_analysis.sqlite — run ingest first"; exit 1; \
	fi; \
	PYTHONPATH=. "$$PY" research/analyze_tracked_hacks.py

clean:
	rm -rf build output
