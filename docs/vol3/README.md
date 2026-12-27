# Boundless Black 2 Vol. III: The Complete Trilogy

Vol. III joins Pokémon Black, Vol. II and Johto in one 24-badge campaign. It runs on New Nintendo 3DS only and is in alpha.

## The campaign

| Act | Player | Story |
| --- | --- | --- |
| I | Hilbert | The events of Black, starting in Nuvema Town |
| II | Rosa | Vol. II's Unova story, two years later, starting in Aspertia City |
| III | Rosa, then both | Johto and Kanto, two returns to the past, then Red in the postgame |

A new game asks who goes first. Start with Hilbert to play in story order. Start with Rosa and Act I follows as Hilbert's memories after the Giant Chasm fracture (before Iris, who moves to postgame). Each act begins with its own starter, party and bag. Hilbert joins Rosa for good in Kanto's Power Plant: from then on SELECT switches between them, they share one party, Bag and wallet, and his Act I and Johto Pokémon are in the PC. Rosa's Act II team follows after Giant Chasm. Each act ends with the credits and THE END, then Continue starts the next one.

Choose Continue after the true ending. Celebi joins you at level 70 in your bedroom in Nuvema Town. If your party is full, check your PC. If both are full or you finished the story before this gift was added, make room and visit the Ilex Forest shrine.

After the true ending, check the [postgame encounter list](../../data/vol3/placements.json). At a shared Poké Ball, catch the first Pokémon and interact again for the next one. You can retry after fleeing or knocking it out. The Sinnoh section lists planned encounters that are unavailable in this release, including Palkia.

Act III Johto follows Mainland-first order from Olivine Harbor north to Ecruteak: Morty (Cap 24, Surf) -> Chuck (Cap 29, Fly) -> Jasmine (Cap 34) -> Falkner (Cap 39, Strength) -> Bugsy (Cap 44, Cut) -> Whitney (Cap 49) -> Pryce (Cap 54) -> Clair (Cap 59, Waterfall/Dive). The Ilex Forest siege, Ho-Oh and Kanto follow at Cap 62. After the true ending, Kanto's eight Leaders battle at Viridian Gym. [Story architecture](story_architecture.md) has the scene order and flags.

Easy, Normal, Challenge and the optional Nuzlocke rules work as they do in Vol. II. The [Strategy Guide](https://vol2.pokebw.dev/) has a Vol. III edition with walkthroughs, teams, encounters and maps for all three acts. For what Vol. II already changes, see the [Vol. II reference](../vol2/README.md).

## Installing and saves

- Vol. III is a separate HOME Menu title, so it can sit beside Vol. I or II.
- Its save is `sdmc:/3ds/pokebw-3ds/boundless-vol3/save.sav`, 2 MiB. A Vol. I or II save does not load in Vol. III, and DS hardware and melonDS cannot open a Vol. III save.
- The web patcher lists Vol. III as coming soon. Until then, build it from your own cartridge dumps.

## Building

You need the [normal setup](../operations/00_development.md) plus a clean Pokémon Black (USA, Europe) in `roms/`.

```sh
make 3ds-vol3            # Vol. I + II ROMs, then the Vol. III pak, ELF and CIA
make install-3ds-vol3    # the same, then install over Wi-Fi
make 3ds-vol3-cia        # pak, ELF and CIA from the current Vol. II ROM
make 3ds-vol3-elf        # code only
make 3ds-vol3-debug      # debug ELF for the testbed
```

The CIA is `build/cia-variants/boundless-vol3/bb2_vol3.cia`.

## How it is built

Vol. III adds to Vol. II rather than copying it.

1. `tools/vol3/build_vol3_pak.py` takes the finished Vol. II ROM and appends the Black maps, scripts, text and trainers that Act I needs. Black's ids move to free ranges defined in [`vol3_layout.py`](../../tools/vol3/vol3_layout.py) and [`vol3_bw1_offsets.h`](../../compat/boundless-vol3/src/vol3_bw1_offsets.h).
2. [`compat/boundless-vol3/`](../../compat/boundless-vol3/README.md) extends `compat/boundless-b2/` with the campaign, the Act I script commands and the save slots.
3. `tools/vol3/build_vol3_cia.py` packages both with the Vol. III title ID.

A change to Vol. I, Vol. II or `compat/boundless-b2/` therefore reaches Vol. III too. Before you edit shared code, read [why Black 2 ids mean something else in Act I](../internals/03_3ds-port-and-patches.md#non-negotiable-invariants).

## Data

`data/vol3/` holds the specs. `make validate-vol3` checks them against the C tables and the Vol. II data without a ROM, and CI runs the same check.

| Files | Contents |
| --- | --- |
| `level_curve.json`, `curriculum.json` | Level caps for each act and what each Act I leader teaches |
| `bw1_*.json`, `act_one_trainers.json`, `field_events.json` | Act I encounters, trainers, gifts, pickups, maps and events |
| `bw2_trilogy_overlay.json`, `johto_trilogy_overlay.json` | Encounter and boss changes on top of Vol. II for Acts II and III |
| `trainer_teams.json`, `mega_stones.json`, `statics.json` | Teams, Mega Stones and one-time encounters across the acts |
| `trilogy_dex_manifest.json` | Where every species can be found |
| `route_tactics.json`, `progression_policy.json` | Challenge tactics, and reviewed odds of catching an answer to each early boss |

The rules these files follow are in [the Vol. III doctrine](DOCTRINE.md). After an edit, rebuild the guide's copies with the exporters in `tools/vol3/`. To test in the emulator, see [Vol. III testing](../internals/06_testing.md#vol-iii).
