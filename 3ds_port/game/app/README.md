# 3ds_port/game/app

The resident program links `start.c`, `port_osd.c` and `port_rompick.c` from this directory. The other files are upstream
imports that no target builds; the display pipeline lives in `3ds_port/game/resident/`. See
[docs/3ds/ARCHITECTURE.md](../../../docs/3ds/ARCHITECTURE.md) §4.2–4.8.
