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

# Paths to clean vanilla ROMs (override on command line or env: make base-roms BLACK2_ROM=... WHITE2_ROM=...)
BLACK2_ROM  ?= $(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds
WHITE2_ROM  ?= $(HOME)/ROMS/Pokémon/NDS/Pokémon White 2 (USA, Europe).nds

BB2_PATCH   := patches/upstream/boundless-black-2-v1.1.0.xdelta
CW_PATCH    := patches/upstream/CascadeWhitePatch_0.1.82.xdelta

BB2_ROM     := roms/boundless_black2.nds
CW_ROM      := roms/cascade_white.nds
ENH_ROM     := roms/boundless_black2_enhanced.nds
REDUX_ROM   := build/bb2_enhanced_redux.nds

OUT_BB2_XDELTA   := output/boundless-black-2-v1.1.0-cascade-features.xdelta
OUT_B2_XDELTA    := output/boundless-black-2-v1.1.0-with-cascade-features-from-black2.xdelta
OUT_REDUX_XDELTA := output/boundless-black2-redux.xdelta

CFLAGS         := -target armv5te-none-eabi -mthumb -march=armv5te -Os -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra
PAYLOAD_CFLAGS := -target armv5te-none-eabi -mthumb -march=armv5te -Oz -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra -flto

.NOTPARALLEL:
.PHONY: all dev release handoff doctor 3ds-sync test-nds test-battles test-redux test-fast test-web verify-docs prune-stale setup base-roms payload rom verify verify-redux xdelta validate-redux redux redux-xdelta guide-maps guide guide-pages serve-pages web-dev release-cia release-cia-local check-patches update-upstream clean help

help:
	@echo "bw2-boundless (Boundless Black 2 Enhanced + Redux) — Targets:"
	@echo "  make doctor           Check toolchain, vanilla ROMs, handoff contract, libretro core, and bw2-3ds link"
	@echo "  make setup            Create .venv and install Python dependencies (ndspy, capstone, pillow)"
	@echo "  make base-roms        Generate roms/boundless_black2.nds and roms/cascade_white.nds from vanilla ROMs"
	@echo "  make dev              Fast dev iteration: payload -> rom -> redux -> verify-redux -> handoff (no slow -9 xdelta)"
	@echo "  make release          Full release build: Layer 1 (incl. built-in Nuzlocke) + Redux + round-trip xdeltas + handoff"
	@echo "  make handoff          Emit/refresh output/handoff.json build contract for bw2-3ds (cached, <50ms)"
	@echo "  make 3ds-sync         Sync latest output/handoff.json into sibling bw2-3ds and rebuild CIA/RomFS"
	@echo "  make test-nds         Run declarative headless NDS smoke suite (tools/nds_harness.py)"
	@echo "  make test-battles     Run parallel headless battle suite with live RAM telemetry (tools/battle_lab.py)"
	@echo "  make test-redux       Run full Redux doctrine & ROM gate test suite (tests/test_redux_gates.py)"
	@echo "  make test-fast        Run fast validation + docs parity + targeted Redux gates"
	@echo "  make test-web         Run Svelte 5 Strategy Guide unit tests (cd web && bun test)"
	@echo "  make verify-docs      Verify single-source documentation parity across README and docs/"
	@echo "  make payload          Compile per-feature ARM9/overlay C & asm -> build/{payload,ov140_ext,pokedex_ext,dexnav_app,dexnav_panel}.bin"
	@echo "  make rom              Build Layer 1 Base Enhanced ROM (roms/boundless_black2_enhanced.nds, incl. opt-in Nuzlocke)"
	@echo "  make verify           Run exhaustive verification on Layer 1 Base ROM"
	@echo "  make xdelta           Build & round-trip verify Layer 1 Base .xdelta patches"
	@echo "  make validate-redux   Run 13-Law Doctrine validator against data/redux/*.json"
	@echo "  make redux            Compile Layer 2 Optional Redux ROM (build/bb2_enhanced_redux.nds)"
	@echo "  make verify-redux     Verify all 27 Redux NARCs (incl. byte-exact a/0/0/2 Mega/Regional Pokédex entries, a/0/1/2 Challenge offsets, a/0/2/4 117 prices, a/0/6/5[1017] 128 Megas, a/1/2/4 164 egg moves, a/1/6/3 35 trades, TML1, 20 Grottos, 57 boss overrides, Pokédex Habitats & Areas)"
	@echo "  make redux-xdelta     Emit, verify-redux & round-trip verify Layer 2 Redux .xdelta patch"
	@echo "  make guide-maps       Compile 3D DS map renderer and render all route/city/dungeon atlas maps"
	@echo "  make guide            Unified build: extract ROM data/maps/animations -> docs/redux/guide_assets.zip & build Svelte 5 PWA (web/dist/)"
	@echo "  make guide-pages      Unpack committed ROM snapshot & build Svelte 5 PWA with Bun (no .nds ROM required)"
	@echo "  make serve-pages      Build & preview the production Svelte 5 PWA locally on http://127.0.0.1:4173"
	@echo "  make web-dev          Start Vite HMR dev server for editing Svelte/CSS/TS live (http://localhost:5173)"
	@echo "  make release-cia      Full release: build Enhanced+Redux -> plug into bw2-3ds -> build .cia -> diff vs vanilla Black 2 -> update web patcher manifest"
	@echo "  make release-cia-local Same as release-cia + stages local chunks in web/public/patcher/releases/ for instant preview"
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
	@test -f "$(BLACK2_ROM)" || (echo "ERROR: Clean Black 2 ROM not found at: $(BLACK2_ROM)" && echo "Pass BLACK2_ROM=/path/to/Black2.nds" && exit 1)
	@test -f "$(WHITE2_ROM)" || (echo "ERROR: Clean White 2 ROM not found at: $(WHITE2_ROM)" && echo "Pass WHITE2_ROM=/path/to/White2.nds" && exit 1)
	@echo "Patching clean Black 2 -> $(BB2_ROM)..."
	$(XDELTA3) -f -d -B 536870912 -s "$(BLACK2_ROM)" "$(BB2_PATCH)" "$(BB2_ROM)"
	@echo "Patching clean White 2 -> $(CW_ROM)..."
	$(XDELTA3) -f -d -B 536870912 -s "$(WHITE2_ROM)" "$(CW_PATCH)" "$(CW_ROM)"
	@echo "Base ROMs generated successfully."

PAYLOAD_OBJS := \
	build/trampolines.o \
	build/battle_scan.o \
	build/battle_bg_3d.o \
	build/difficulty_rules.o \
	build/overworld_qol.o \
	build/quick_save.o \
	build/bag_autosort.o \
	build/ui_themes.o \
	build/mega_pokedex.o \
	build/stability_fixes.o \
	build/ai_overhaul.o \
	build/ability_modernization.o \
	build/battle_info.o \
	build/capture_swap.o \
	build/bw1_trainers.o

build/battle_scan.o: src/battle_scan.c src/bw2_addrs.h
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/battle_bg_3d.o: src/battle_bg_3d.c src/bw2_addrs.h src/zone_bg_table.h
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

build/ai_overhaul.o: src/ai_overhaul.c
	@mkdir -p build
	$(ARM_CC) $(PAYLOAD_CFLAGS) -c $< -o $@

build/ability_modernization.o: src/ability_modernization.c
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

build/trampolines.o: src/trampolines.s
	@mkdir -p build
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c $< -o $@

build/payload.elf: $(PAYLOAD_OBJS) src/linker.ld
	$(ARM_LD) -T src/linker.ld $(PAYLOAD_OBJS) -o $@

build/payload.bin: build/payload.elf
	$(ARM_OBJCOPY) -O binary $< $@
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
	@test -f "$(BB2_ROM)" && test -f "$(CW_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/build_patch.py

verify:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py

validate-redux:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py

verify-docs:
	PYTHONPATH=. $(PYTHON) tools/verify_docs.py

test-redux:
	PYTHONPATH=. $(PYTHON) -m unittest tests/test_redux_gates.py -v

test-web:
	@if [ ! -f web/src/generated/meta.json ]; then \
		PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
		"$$PY" tools/guide/export_web_data.py --unpack --web web; \
	fi
	@cd web && (test -d node_modules || bun install) && bun run check && bun test

test-fast:
	PYTHONPATH=. $(PYTHON) tools/validate_redux.py
	PYTHONPATH=. $(PYTHON) tools/verify_docs.py
	PYTHONPATH=. $(PYTHON) -m unittest -v \
		tests.test_redux_gates.TestReduxGates.test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks \
		tests.test_redux_gates.TestReduxGates.test_41_cameo_held_mega_stones_ether_and_c_payload_sync \
		tests.test_redux_gates.TestReduxGates.test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks \
		tests.test_redux_gates.TestReduxGates.test_43_distinct_dungeon_land_pools_and_johto_stage_reachability \
		tests.test_redux_gates.TestReduxGates.test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp

redux:
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	PYTHONPATH=. $(PYTHON) tools/build_redux.py --base "$(ENH_ROM)" --out "$(REDUX_ROM)"

verify-redux:
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py --rom "$(REDUX_ROM)" --with-redux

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
	@test -f "$(REDUX_ROM)" || (echo "ERROR: $(REDUX_ROM) not found. Run 'make redux' first." && exit 1)
	@if [ ! -f build/guide_assets/maps/maps_manifest.json ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/render_all_maps.py; \
	fi
	@if [ ! -f docs/redux/rom_ani.bin ] || [ "$(REDUX_ROM)" -nt docs/redux/rom_ani.bin ]; then \
		PYTHONPATH=. $(PYTHON) tools/guide/export_rom_ani.py; \
	fi
	PYTHONPATH=. $(PYTHON) tools/guide/build_full_guide.py
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

guide-pages:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/guide/export_web_data.py --unpack --web web
	@cd web && (test -d node_modules || bun install) && bun run check && bun run build

serve-pages: guide-pages
	@echo "Serving Svelte 5 PWA production bundle at http://127.0.0.1:4173/ (Ctrl+C to stop)"
	@cd web && bun run preview -- --host 127.0.0.1 --port 4173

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
		--include-vanilla-cia \
		$(CIA_FLAGS)

# Same pipeline, plus stages the chunked .vcdiff.gz files directly into web/public/patcher/releases/ (gitignored) for immediate local browser testing via `make serve-pages`
release-cia-local:
	@PY="$(PYTHON)"; [ -x "$$PY" ] || PY="python3"; \
	"$$PY" tools/release_cia.py \
		$(if $(BW2_3DS_DIR),--bw2-3ds "$(BW2_3DS_DIR)") \
		--vanilla-rom "$(BLACK2_ROM)" \
		--include-vanilla-cia \
		--stage-web-public \
		$(CIA_FLAGS)

check-patches:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --check

update-upstream:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --pull

clean:
	rm -rf build output
