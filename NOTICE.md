# Notices

This project is GPL-3.0 (LICENSE). The hardware, program, pack, builder and build-support imports come from Ezequiel Luppino's GPL-3.0 Black 2 port
at `1e285ca10a81d74bcd520bf4caa7ab6b0eb7c3c7` (`v0.7.0`), derived from GabeSud0's pokeplatinum-3ds (`ff08704cd8846757711245c0378b173c72373b41`). Its file-level provenance
is recorded in `3ds_port/nitro/UPSTREAM.json` and `3ds_port/UPSTREAM_*.json`; embedded third-party notices remain authoritative for their files
(including the dual-license notice in `third_party/stb_image.h` and the MIT license notice in `third_party/pl_mpeg.h` by Dominic Szablewski). Upstream projects and references:

- [pokebw2](https://github.com/fuddlesworth/pokebw2): the decompilation (fetched at build time, not vendored).
- [Black-And-White-2-3DS](https://github.com/EzequielLuppino/Black-And-White-2-3DS) (Ezequiel Luppino): the hardware layer, pipeline, data pack reader and builder, imported as starting code.
- [Pokemon-Black2-White2-New3ds](https://github.com/unowncollectables/Pokemon-Black2-White2-New3ds): save-field alignment, map-load cache, fog and logging techniques.
- [Frigate](https://github.com/CallanCampos/Frigate): audit map of Black 2's hardware-facing SDK files, replay/oracle tools, save validation.
- [pokeplatinum-3ds](https://github.com/GabeSud0/pokeplatinum-3ds): the DS hardware layer (`3ds_port/nitro`), layout, renderer and compositor design, builder flow.
- [Pokemon-HeartGold-SoulSilver-New3ds](https://github.com/unowncollectables/Pokemon-HeartGold-SoulSilver-New3ds): cache and threading techniques.

Emerald 3DS (CC BY-NC-SA 4.0) is studied for ideas only; none of its code is used.

Pokémon is a trademark of Nintendo, Game Freak and The Pokémon Company. This project is not affiliated with them.
