# Boundless Black 2 Enhanced — Unified Build Pipeline
SHELL := /bin/zsh

PYTHON      ?= .venv/bin/python3
XDELTA3     ?= xdelta3
ARM_CC      ?= clang

# Auto-detect LLVM linker/binutils (PATH, then ~/.swiftly/bin, then Homebrew llvm)
LLVM_SEARCH := $(shell for d in "" "$(HOME)/.swiftly/bin/" "/opt/homebrew/opt/llvm/bin/" "/usr/local/opt/llvm/bin/"; do \
	if command -v "$${d}ld.lld" >/dev/null 2>&1; then echo "$$d"; break; fi; done)
ARM_LD      ?= $(LLVM_SEARCH)ld.lld
ARM_OBJCOPY ?= $(LLVM_SEARCH)llvm-objcopy
LLVM_NM     ?= $(LLVM_SEARCH)llvm-nm

# Paths to clean vanilla ROMs (override on command line or env: make base-roms BLACK2_ROM=... WHITE2_ROM=...)
BLACK2_ROM  ?= $(HOME)/ROMS/Pokémon/NDS/Pokémon Black 2 (USA, Europe).nds
WHITE2_ROM  ?= $(HOME)/ROMS/Pokémon/NDS/Pokémon White 2 (USA, Europe).nds

BB2_PATCH   := patches/upstream/boundless-black-2-v1.0.10.xdelta
CW_PATCH    := patches/upstream/CascadeWhitePatch_0.1.82.xdelta

BB2_ROM     := roms/boundless_black2.nds
CW_ROM      := roms/cascade_white.nds
ENH_ROM     := roms/boundless_black2_enhanced.nds

OUT_BB2_XDELTA := output/boundless-black-2-v1.0.10-cascade-features.xdelta
OUT_B2_XDELTA  := output/boundless-black-2-v1.0.10-with-cascade-features-from-black2.xdelta

CFLAGS := -target armv5te-none-eabi -mthumb -march=armv5te -Os -ffreestanding -fno-builtin -fno-exceptions -Wall -Wextra

.PHONY: all setup base-roms payload rom verify xdelta check-patches update-upstream clean help

help:
	@echo "Boundless Black 2 Enhanced — Targets:"
	@echo "  make setup            Create .venv and install Python dependencies (ndspy, capstone)"
	@echo "  make base-roms        Generate roms/boundless_black2.nds and roms/cascade_white.nds from vanilla ROMs"
	@echo "  make payload          Compile src/*.c + src/trampolines.s -> build/payload.bin"
	@echo "  make rom              Build roms/boundless_black2_enhanced.nds (all 6 feature suites)"
	@echo "  make verify           Run exhaustive structural, ARM9, overlay, AI, OST, Collection & asset checks"
	@echo "  make xdelta           Build & round-trip SHA-256 verify both distributable .xdelta patches"
	@echo "  make check-patches    Verify all tracked base patches & submodules against patches/manifest.json"
	@echo "  make update-upstream  Fetch latest upstream git submodules (Collection + OST) and report changes"
	@echo "  make all              Run payload -> rom -> verify -> xdelta"
	@echo "  make clean            Remove build/ and output/ (preserves roms/)"

all: payload rom verify xdelta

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

build/payload.o: src/payload.c src/zone_bg_table.h
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c src/payload.c -o $@

build/ai_overhaul.o: src/ai_overhaul.c
	@mkdir -p build
	$(ARM_CC) $(CFLAGS) -c src/ai_overhaul.c -o $@

build/trampolines.o: src/trampolines.s
	@mkdir -p build
	$(ARM_CC) -target armv5te-none-eabi -mthumb -march=armv5te -c src/trampolines.s -o $@

build/payload.elf: build/trampolines.o build/payload.o build/ai_overhaul.o src/linker.ld
	$(ARM_LD) -T src/linker.ld build/trampolines.o build/payload.o build/ai_overhaul.o -o $@

build/payload.bin: build/payload.elf
	$(ARM_OBJCOPY) -O binary $< $@
	@ls -lh $@

payload: build/payload.bin

rom: payload
	@test -f "$(BB2_ROM)" && test -f "$(CW_ROM)" || (echo "ERROR: Missing base ROMs in roms/. Run 'make base-roms' first." && exit 1)
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/build_patch.py

verify:
	LLVM_NM="$(LLVM_NM)" PYTHONPATH=. $(PYTHON) tools/verify_rom.py

xdelta:
	@mkdir -p output
	@test -f "$(ENH_ROM)" || (echo "ERROR: $(ENH_ROM) not found. Run 'make rom' first." && exit 1)
	@echo "Generating delta on top of Boundless Black 2 v1.0.10..."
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

check-patches:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --check

update-upstream:
	PYTHONPATH=. $(PYTHON) tools/update_patches.py --pull

clean:
	rm -rf build output
