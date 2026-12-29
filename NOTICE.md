# Notices

Original software contributed to Pokémon Unwritten and Boundless Black 2 Vol. I is licensed under the
[GNU General Public License version 3](LICENSE). This covers project-authored
code in the NDS and native ports, shared rules, Guide, relay, tools and tests.
Individual upstream notices still apply. Changes to imported code are recorded
in the patch stacks and revision history.

The project grants no additional rights to third-party patches, game code,
music, graphics, dialogue, trademarks or other third-party content. All rights
in third-party material remain with their respective owners. Public
availability of this repository or its Strategy Guide assets does not grant
permission for commercial use or standalone redistribution of third-party
material. Files can contain both original code and imported material. See
[PERMISSIONS.md](PERMISSIONS.md) for scope and unresolved permissions. Credits
acknowledge contributors and references without claiming rights over their work.

This repository does not distribute Nintendo DS or Nintendo 3DS ROMs, CIA
packages, extracted game images, BIOS/firmware, or save files. The patches and
build tools require your own legally obtained, unmodified copies of the
compatible games. Users are responsible for complying with applicable law.

## Native New 3DS Port (`3ds_port/`, `builder/`, `compat/`, `patches/{pokebw2,port}/`, `tools/port/`, `tools/upstream/`, `wideart/`, `relay/`)

Imported into `pokemon-unwritten` as a clean snapshot from `pokebw-3ds` (`wSedlacek/bw2-3ds`) at commit `a09ef5a` (PR #32).

The hardware, program, pack, builder, and build-support imports come from Ezequiel Luppino's GPL-3.0 Black 2 port at the revision in [upstream.lock](upstream.lock), derived from GabeSud0's `pokeplatinum-3ds`. File-level provenance is recorded in `3ds_port/nitro/UPSTREAM.json` and `3ds_port/UPSTREAM_*.json`; embedded third-party notices remain authoritative for their files (including the dual-license notice in `third_party/stb_image.h` and the MIT license notice in `third_party/pl_mpeg.h` by Dominic Szablewski). Upstream projects and references:

- [Griseous Platinum in Adamant Diamond & Lustrous Pearl](https://github.com/logdog2325/AdamantDiamond-LustrousPearl) by logdog2325 ([MIT](LICENSES/Griseous-Platinum.txt)) informed the Unwritten lighting, stair and trainer portrait conversions and provides the optional story checkpoints.
- [Platinum Reforged](https://github.com/smoldice/platinum-reforged-anvil) by smoldice supplies the Sinnoh maps, music, and battle backgrounds reused across Pokémon Unwritten when built with a local Platinum Reforged ROM.
- [Boundless-Black-2-Native-PC](https://github.com/Millennium005/Boundless-Black-2-Native-PC) by Millennium005 (`v1.0.27–v1.0.30`): six handmade 3D battle stages (`patches/nds/pc_battle_bgs/`), updated layered Mega Evolution animation assets (`compat/boundless-b2/assets/mega_anim.bin`), and overworld lighting/atmosphere polish (night glowing lamps/windows, indoor snow suppression, grounded indoor shadows).
- [pokebw2](https://github.com/fuddlesworth/pokebw2): the decompilation (fetched at build time, not vendored).
- [Black-And-White-2-3DS](https://github.com/EzequielLuppino/Black-And-White-2-3DS) (Ezequiel Luppino): hardware layer, pipeline, data pack reader, and builder.
- [Pokemon-Black2-White2-New3ds](https://github.com/unowncollectables/Pokemon-Black2-White2-New3ds): save-field alignment, map-load cache, fog, and logging techniques.
- [Frigate](https://github.com/CallanCampos/Frigate): audit map of Black 2's hardware-facing SDK files, replay/oracle tools, and save validation.
- [pokeplatinum-3ds](https://github.com/GabeSud0/pokeplatinum-3ds): DS hardware layer (`3ds_port/nitro`), layout, renderer, compositor, and 3D banner pipeline.
- [Pokemon-HeartGold-SoulSilver-New3ds](https://github.com/unowncollectables/Pokemon-HeartGold-SoulSilver-New3ds): cache and threading techniques.

Emerald 3DS (CC BY-NC-SA 4.0) is studied for ideas only; none of its code is used.

## Vol. I, Pokémon Unwritten & Strategy Guide (`nds/`, `shared/`, `data/`, `patches/nds/`, `web/`)

The [NDS manifest](patches/nds/manifest.json) records versions, hashes and
submodule pins. The [permissions register](PERMISSIONS.md) includes additional
sources outside the manifest. This is an independent community project.
magickappy has not endorsed it. Pokémon Unwritten builds on the Vol. I ROM and base NARC pipeline, so the same credits apply to it.

- **magickappy and contributors** — Boundless Black 2
- **mymicrowaveisdry-web** — Extra Patch Collection
- **Background_Border_33 and rep0mancer** — Definitive Edition moves, learnsets and TMs
- **Background_Border_33** — shared the Overworld Encounters patch
- **teezgo** — Complete OST Patch (`2026-12-28`, 36 trainer + 39 legendary/mythical themes) and Battle Transitions V32.3 (84 legendary, mythical, and Ultra Beast cut-ins)
- **Millennium005** — Boundless Black 2 Native PC (`v1.0.27–v1.0.30`): six handmade 3D battle stages (`patches/nds/pc_battle_bgs/`), updated Mega Evolution animation assets (`compat/boundless-b2/assets/mega_anim.bin`), and 3DS overworld lighting/atmosphere polish
- **mnghhub** — [bb2-hardcore](https://github.com/mnghhub/bb2-hardcore) inspired Talk-to-Rematch for beaten generic field trainers (original clean-room C implementation in `shared/trainer_rematch.h`, `nds/payload/trainer_rematch.c`, and `compat/boundless-b2/`)
- **CharizardMT** — Co-wrote the story with William Sedlacek and contributed many of its ideas. His Boundless Black 2 Deluxe Edition patch supplied the jukebox catalog (242 tracks in 11 categories), 130 dialogue and tournament text edits, and corrections to dialogue and truncated Pokédex entries.
- **B4Ya** — Community Guide and [BB2-LiveSync](LICENSES/BB2-LiveSync.txt)

## Component notices

- Zenju's xBRZ scaler adaptation is GPLv3. See `3ds_port/nitro/src/port_xbrz.c`.
- Sean Barrett's stb_image retains both alternatives in `3ds_port/nitro/third_party/stb_image.h`.
  Dominic Szablewski's [pl_mpeg](LICENSES/pl_mpeg.txt) is MIT licensed.
- devkitPro's [libctru](LICENSES/libctru.txt) and [citro3d](LICENSES/citro3d.txt)
  retain their zlib notices. Versions are pinned in `upstream.lock`.
- Both `tools/port/banner3d/` and `tools/upstream/banner3d/` include Floogle's
  MIT-licensed pycgfx and the Black Ops One font under OFL 1.1. See
  `pycgfx/LICENSE` and `dev/fonts/OFL.txt` in each tree.
- [Lucide and Feather icons](LICENSES/Lucide.txt) retain their ISC and MIT terms.
  The Guide bundles Fraunces, Instrument Sans and JetBrains Mono under OFL 1.1.
  The production Guide includes dependency and font notices in `licenses.txt`.
- Vendored lint rules carry local notices for [anti-slop](web/tools/oxlint/anti-slop/LICENSE),
  [ESLint Stylistic](web/tools/oxlint/anti-slop/vendor/eslint-stylistic/LICENSE)
  and [T3 Code](web/tools/oxlint/t3code/LICENSE).

Pokémon, Pokémon Black, Pokémon Black 2, Pokémon White 2, Nintendo DS, Nintendo
3DS, and related names, characters, graphics, audio, and assets are trademarks
or copyrighted works of their respective owners. This unofficial, non-commercial
fan project is not affiliated with, endorsed by, or sponsored by Nintendo, Game
Freak, Creatures Inc., or The Pokémon Company. Please support the official
release.
