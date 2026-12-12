# Boundless Black 2 Enhanced

A reproducible ARM9/overlay/NARC build pipeline that merges **seven feature suites** cleanly on top of **Pokémon Boundless Black 2 `v1.0.10`** with zero memory, overlay, or NitroFS conflicts, and outputs verified `.xdelta` patches.

> **Important:** This repository tracks **only** source code, build/verification tooling, documentation, and upstream binary patches/submodules. **No proprietary Nintendo DS ROMs (`.nds`) or save files (`.sav`) are committed.**

---

## Included Feature Suites

| # | Suite | Upstream / Source | Highlights |
|---|---|---|---|
| 1 | **Boundless Black 2 Base** | `v1.0.10` (`patches/upstream/boundless-black-2-v1.0.10.xdelta`) | Gens 1–9 Pokémon + Megas, Johto second region, DexNav, Following Pokémon, Modern items/moves/abilities, Global EXP Share, Level Caps |
| 2 | **Boundless Black 2 Extra Collection** | `v1.0.10 r26` (git submodule: `patches/upstream/bb2-patch-collection`) | Instant text & HP/EXP bars, 2x/3x/5x battle speed, Shiny Sparkle, DexNav Touch/ORAS/Level Cap/Hunt, Battle Info (type icons, effectiveness, catch rate), Level Cap toggle, HM Move Relearner, Shiny Escape prompt, optional Nuzlocke Challenge |
| 3 | **Definitive Edition — Updated Moves Only** | `v1.0.10.6` (git submodule: `patches/upstream/bb2-definitive-edition`) | **142 newly added moves** (Population Bomb, Bitter Malice, Rage Fist, Core Enforcer, Thousand Arrows, Nihil Light, Glaive Rush, etc.) with battle handlers (`OV 167`, `AL[4]`, `AL[5]`, relocated `AL[9]`), move animations (`a/0/6/5[844]`), **1,193 updated level-up learnsets**, **729 egg-move lists**, and **TM120–TM125** — strictly excluding Definitive's 3D backdrops, stylist, EV/IV editor, and overworld catching |
| 4 | **Complete OST Patch (Trainers & Legendaries)** | `V24` (git submodule: `patches/upstream/bb2-ost-patch`) | Custom trainer & legendary battle themes via compacted/deduplicated `swan_sound_data.sdat`, PWT music table (`a/2/4/7`), extended `AL[4]`, and `OV 36` track selector |
| 5 | **Battle Scan** | Ported from Cascade White `0.1.82` (`src/payload.c`) | Hold **L** or **R** when opening **Pokémon / Summary** in battle to inspect the enemy team's typing, stats, moves, items, and abilities in-game |
| 6 | **3D Animated Battle Backgrounds** | Ported from Cascade White `0.1.82` (`src/payload.c`, `src/zone_bg_table.h`, `a/0/1/1`, `a/1/5/1`) | Animated 3D battle backgrounds for Unova locations up through Clay split; late Unova & Johto cleanly fall back to native BB2 backgrounds (`OV 166` Heap `0x52` expanded `4 KB -> 8 KB` to prevent post-battle OOM) |
| 7 | **Enemy Battle AI Overhaul** | Ported from Cascade White `0.1.82` (`src/ai_overhaul.c`, remapped `a/1/6/9`) | Smarter damage calculation, switch-in evaluation, Illusion tracking, and 9 `OV 170` AI VM opcode hooks with Cascade White move/ability/item IDs remapped cleanly to Boundless Black 2 Gen 6–9 IDs |
| 8 | **Overworld Encounters** | Ported & relocated from `v1.0.9` BPS (`patches/upstream/BoundlessBlack2-v1.0.9-OverworldEncounters.bps`) | Roaming wild Pokémon sprites in tall grass, relocated for BB2 `v1.0.10` + OST `AL[4]` and chained cleanly into Boundless Collection's wild-battle hook (`0x02234194 -> 0x02168645`) |

---

## Prerequisites

- **macOS / Linux** with:
  - `python3` (3.10+)
  - `xdelta3` (`brew install xdelta`)
  - `clang` with `armv5te-none-eabi` target support
  - LLVM binutils: `ld.lld`, `llvm-objcopy`, `llvm-nm` (on `PATH`, `~/.swiftly/bin/`, or `/opt/homebrew/opt/llvm/bin/`)
- **Clean vanilla ROMs** (supply locally; never commit):
  - **Pokémon Black 2 (USA, Europe).nds** (`512 MB`, SHA-256 `2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a`)
  - **Pokémon White 2 (USA, Europe).nds** (`512 MB`, SHA-256 `3e50aec3db401332175a5d2b5fe2a68ac1a05ec63995dba9d1506b1b51837446`)

---

## Quick Start

```bash
# 1. Clone with upstream submodules
git clone --recursive <repo-url>
cd <repo-dir>

# 2. Set up Python venv (.venv) and verify CLI tools
make setup

# 3. Verify all tracked base patches & submodules match patches/manifest.json
make check-patches

# 4. Build untracked intermediate base ROMs from your local vanilla ROMs
make base-roms \
  BLACK2_ROM="/path/to/Pokémon Black 2 (USA, Europe).nds" \
  WHITE2_ROM="/path/to/Pokémon White 2 (USA, Europe).nds"

# 5. Compile C/ASM payload, assemble enhanced ROM, run full verifier, and build .xdelta patches
make all
```

### Outputs

- `roms/boundless_black2_enhanced.nds` — Ready-to-play combined ROM (`504.42 MB`, untracked)
- `output/boundless-black-2-v1.0.10-cascade-features.xdelta` — Patch on top of **Boundless Black 2 `v1.0.10`** (`~32 MB`, round-trip SHA-256 verified)
- `output/boundless-black-2-v1.0.10-with-cascade-features-from-black2.xdelta` — All-in-one patch on top of clean **Pokémon Black 2 (USA, Europe)** (`~87 MB`, round-trip SHA-256 verified)

---

## Emulator Notes

- Run in **Nintendo DS mode** (e.g., melonDS DS mode), **not DSi/TWL mode**. Boundless Black 2 expands ARM9 beyond DSi secure-hash bounds; the TWL header region is cleanly relocated to `0x1F800000` so NTR and TWL regions never overlap, and standard DS mode boots cleanly with all 9 ARM9 autoload segments.
- **Battle Scan usage:** During any battle, hold **L** or **R** while selecting **Pokémon** (or opening a Pokémon's Summary) to browse the opponent's team.

---

## Repository Layout

```text
├── Makefile                    # Reproducible setup, base-roms, payload, rom, verify, xdelta, update-upstream
├── requirements.txt            # Python deps (ndspy, capstone)
├── src/
│   ├── linker.ld               # ARM9 Autoload[7] linker script (base 0x02236480)
│   ├── trampolines.s           # Thumb entry trampolines (Battle Scan, 3D BGs)
│   ├── payload.c               # Battle Scan & 3D Animated Background hooks
│   ├── zone_bg_table.h         # Unova ZoneID -> 3D battle background mapping table
│   └── ai_overhaul.c           # Enemy Battle AI hooks + 9 OV 170 AI VM opcode handlers
├── tools/
│   ├── build_patch.py          # Merges all 6 suites into roms/boundless_black2_enhanced.nds
│   ├── verify_rom.py           # Exhaustive structural, ARM9, overlay, AI, OST, Collection & asset verifier
│   ├── update_patches.py       # Checks patch hashes & pulls updates from upstream git submodules
│   ├── disasm_dlxf.py          # Reverse-engineering helper for Cascade White DLXF/RPM modules
│   ├── inspect_rpm.py          # RPM relocation/symbol inspector
│   └── melon_helper.swift      # macOS input/screenshot helper for melonDS verification
├── patches/
│   ├── manifest.json           # Pinned versions, URLs, commits, and SHA-256 hashes of all base patches
│   ├── ow_encounters_al6.bin   # Extracted v1.0.9 Overworld Encounters AL6 blob (relocated at build time)
│   ├── ow_encounters_al7.bin   # Extracted v1.0.9 Overworld Encounters AL7 blob (relocated at build time)
│   └── upstream/
│       ├── bb2-patch-collection/  # Git submodule: mymicrowaveisdry-web/boundless-black2-patch-collection
│       ├── bb2-ost-patch/         # Git submodule: teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary
│       ├── bb2-definitive-edition/# Git submodule: rep0mancer/boundless-black-2-graf-keks-definitive-edition (moves only)
│       ├── boundless-black-2-v1.0.10.xdelta
│       ├── CascadeWhitePatch_0.1.82.xdelta
│       └── BoundlessBlack2-v1.0.9-OverworldEncounters.bps
└── docs/
    ├── ARCHITECTURE.md         # Full 10-segment ARM9 memory map, overlay hook table & NitroFS matrix
    └── UPDATING.md             # Step-by-step guide for pulling updates from each upstream patch
```

---

## Pulling Upstream Updates

- **Boundless Collection, Definitive Edition & OST Patch (git submodules) + Boundless Black 2 base:**
  ```bash
  make update-upstream
  make all
  ```
- **Cascade White or Overworld Encounters:** See [docs/UPDATING.md](docs/UPDATING.md) for the exact step-by-step checklist and conflict-resolution rules.

---

## Credits

- **magickappy** — *Pokémon Boundless Black 2*
- **Cascade White Team** — *Cascade White 2* (Battle Scan, 3D Animated Battle Backgrounds, Enemy Battle AI)
- **mymicrowaveisdry-web** — *Boundless Black 2 Extra Patch Collection*
- **Background_Border_33 & rep0mancer** — *Boundless Black 2 Definitive Edition* (142 added moves, learnsets & TM120–TM125)
- **teezgo** — *Boundless Black 2 Complete OST Patch (Trainers & Legendaries)*
- **Overworld Encounters patch author** — *Boundless Black 2 Overworld Encounters*
