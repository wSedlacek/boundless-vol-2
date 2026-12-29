# Pokémon Unwritten

Unwritten joins the two Unova stories and Johto in one 24-badge campaign. It runs on New Nintendo 3DS only and is in alpha.

See the [Sinnoh menu TODO](sinnoh-menu-todo.md) for unavailable services and remaining interface work.

See the [Style Case guide](style-case.md) for outfit controls and reward locations by act.

## The campaign

| Act | Player | Story |
| --- | --- | --- |
| I | Hilbert | The events of Black, starting in Nuvema Town |
| II | Rosa | The Black 2 story, two years later, starting in Aspertia City |
| III | Rosa, then both | Johto and Kanto, two returns to the past, then Red in the postgame |

A new game asks who goes first. Start with Hilbert to play in story order. Start with Rosa and Act I follows as Hilbert's memories after the Giant Chasm fracture (before Iris, who moves to postgame). Each act begins with its own starter, party and bag. Hilbert joins Rosa in Kanto's Power Plant: from then on SELECT switches between them, they share one party, Bag and wallet, and his Act I and Johto Pokémon are in the PC. Rosa's Act II team follows after Giant Chasm. Each act ends with the credits and THE END, then Continue starts the next one.

The [level curve](../../data/unwritten/level_curve.json) resets with each act. On Normal and Challenge the first cap in Hilbert’s Unova is 15. Rosa’s Unova opens at 13. Johto’s first Gym is Morty at a player cap of 24. The [base data](reference/README.md) instead model Johto as a high-level postgame starting with Chuck, so those tables are unsuitable for planning Act III.

Choose different names for Hilbert and Rosa. Each gets a distinct Trainer ID. After they join forces, check the original Trainer’s name and ID on a Pokémon’s summary to see who caught it. Moving it between boxes leaves that record intact.

### The last answer in Accumula

After Giant Chasm, the farewell at Ilex starts automatically. Hilbert returns to Accumula. His answer to N ends the game immediately. Choose **Continue** after the credits to see who came home.

<details>
<summary>Ending spoilers</summary>

| Answer to N | Who comes home | Pokémon you keep |
| --- | --- | --- |
| Repeat your Act I answer | Hilbert in Nuvema | Hilbert’s Pokémon and those from other Trainers |
| Give the opposite answer | Rosa in Aspertia | Rosa’s Pokémon and those from other Trainers |
| Press B at each of N’s three prompts | Hilbert upstairs in Nuvema, both Trainers available | Only a level 5 Celebi |

The first two endings release the departing Trainer’s Pokémon. You keep trades and gifts whose original Trainer is neither Hilbert nor Rosa. These endings lock you to the surviving Trainer’s era. You cannot get Celebi or switch Trainers. Refusing three times brings Celebi to Hilbert’s bedroom. You lose every Pokémon, including those in storage, but keep the Pokédex, both Trainers, time travel and the full postgame.

</details>

After the true ending, check the [postgame encounter list](../../data/unwritten/placements.json). At a shared Poké Ball, catch the first Pokémon and interact again for the next one. You can retry after fleeing or knocking it out. In Act III, Sinnoh opens from the Sinjoh Ruins doorway with all 8 Gyms, Cynthia, the Distortion World, Battle Zone, five Battle Frontier facilities, Veilstone Game Corner, and all 18 Sinnoh legendaries (including Regieleki, Regidrago, Diancie, and Enamorus).

Act III Johto follows Mainland-first order from Olivine Harbor north to Ecruteak: Morty (Cap 24, Surf) -> Chuck (Cap 29, Fly) -> Jasmine (Cap 34) -> Falkner (Cap 39, Strength) -> Bugsy (Cap 44, Cut) -> Whitney (Cap 49) -> Pryce (Cap 54) -> Clair (Cap 59, Waterfall/Dive). The Ilex Forest siege, Ho-Oh and Kanto follow at Cap 62. Once Blue clears the Reception Gate, take the east exit onto Route 22 and walk to Viridian Gym. After meeting Blue there, head to the Power Plant on Route 10. Restoring power opens Silph Co. in Saffron. Misty and Sabrina offer shortcuts from the shelter. Press L on the Town Map to switch between Johto and Kanto. After the ending, the Magnet Train also connects Goldenrod and Saffron. Blaine is in the Seafoam Islands. Blue waits in Viridian until you beat the other seven. [Story architecture](story_architecture.md) has the scene order and flags.

The Reception Gate connects Route 22 with Route 26, Victory Road and Route 28. The Gym challenges, Cerulean Cave, the Fighting Dojo, Pewter Museum and Pal Park open after the true ending. After the ending you can sail between Vermilion and Olivine aboard the S.S. Aqua. In Fuchsia, cross the Pal Park lobby to enter the grounds. At Mt. Moon, take a ladder to the square and choose whether to visit the Clefairy dance.

In Johto, talk to the extra trainers on Routes 32, 34, 35 and 38–45, in Ice Path and Mt. Mortar, and on Victory Road. They offer repeat battles. You’ll need Surf to reach the swimmers on Routes 40 and 41.

Talk to trainers on Kanto’s routes, in caves, at the Fighting Dojo and in Gyms to start an optional battle. You can challenge them again. Upstairs attendants at Pokémon Centers can open your PC. Celadon Department Store and the shop at Mt. Moon carry the same supplies as Poké Marts.

**Jukebox** in Options lets you choose music from all acts. Use L/R to jump between categories and Left/Right to preview tracks. HG, GB, and Sinnoh categories contain the regular and retro arrangements from Heartfelt Gold and the Platinum Reforged soundtrack. Confirm to keep your selection. Press Y to restore area music with your current GB Sounds setting.

**GB Sounds** is a postgame Key Item. After defeating all eight Kanto Gym Leaders, talk to the sound designer on 3F of Celadon Condos. Use GB Sounds in the Key Items pocket to switch between the regular soundtrack and retro arrangements. Your choice is saved. Tracks without a retro version keep playing normally.

Choose Easy, Normal or Challenge when you start a game. The [Strategy Guide](https://unwritten.pokebw.dev/) covers the campaign. The [base tables](reference/README.md) document the balance data before the act-specific changes.

### Optional Act III quest in Sinnoh

Visit the Sinjoh Ruins via the Ruins of Alph. Leave room in your Boxes for your party and remove held Mail. Try to enter the ruins. Giratina’s shadow rises from the snow and lunges at you. You wake up in bed in Twinleaf Town, where Mom and Barry already know you. Choosing a starter on Route 201 puts your old team in storage.

**You can only go home after defeating or catching Giratina.** Leave the Distortion World through Sendoff Spring, then climb back to Spear Pillar. The portal returns you to the left of the Sinjoh Ruins path and fills empty party slots from your old team. The rest stay in your Boxes. From then on, both sides share your party and Boxes, and you can cross either way without beating the Sinnoh League.

## Installing and saves

- Unwritten is a separate HOME Menu title, so it can sit beside Vol. I.
- Its save is `sdmc:/3ds/pokebw-3ds/unwritten/save.sav`, 2 MiB. A Vol. I save does not load in Unwritten, and DS hardware and melonDS cannot open a Unwritten save.
- The web patcher lists Unwritten as coming soon. Until then, build it from your own cartridge dumps.

## Regional sources

- [Heartfelt Gold](https://github.com/Trinsic64/Heartfelt-Gold) by Trinsic64 provides the Johto map overlay, connected Kanto and regional music.
- [Platinum Reforged](https://github.com/smoldice/platinum-reforged-anvil) by smoldice provides Sinnoh maps, music and [battle backgrounds](reforged-battle-backgrounds.md) through the local ROM. Anvil documents the patch format.
- [Griseous Platinum](https://github.com/logdog2325/AdamantDiamond-LustrousPearl) by logdog2325 guided the Sinnoh conversion. The [story audit](../../tools/unwritten/sinnoh_flow.py) checks destinations and event locations against its world and story data.

The [upstream lock](../../upstream.lock) records both Platinum revisions and the Reforged ROM checksum.

## Building

The same CIA includes both eras of Unova, Johto, Kanto and Sinnoh. Complete the [normal setup](../operations/00_development.md), place a clean Pokémon Black (USA, Europe) in `roms/` and run `python3 tools/port/bootstrap.py --source griseous-platinum --shallow` for the story checks.

The [title scenes](../../compat/unwritten/README.md#local-title-assets) also require the original US HeartGold and Platinum cartridges, a decrypted Pokémon Y Legacy image and Mono. Set `BW2_ROM_DIR` to your NDS library and `Y_LEGACY_ROM` to the 3DS image.

For the Johto overlay, place the Heartfelt Gold v1.0.15 `Maps` directory at `roms/heartfelt-gold/Maps` in the main checkout. The packer also recognizes `build/upstream/heartfelt-gold/Maps`. Check `narc_stats.heartfelt_johto_maps` in the pack manifest to confirm the overlay was applied.

For connected Kanto, keep Heartfelt Gold v1.0.15 at `roms/heartfelt_gold_v1.0.15.nds` in the main checkout. Linked worktrees share this copy, and it survives `make clean`. The packer also accepts `build/kanto_reference/heartfelt.nds` and `build/johto_reference/heartfelt_gold_v1.0.15.nds`. The packer reads the expanded map headers, terrain, events and soundtrack directly from that ROM. Kanto uses each map’s assigned theme. Keep it local. Check for `kanto_region` in the pack manifest.

Local Unwritten packages require Platinum Reforged v0.8.2-beta. Place it at `roms/Platinum Reforged (v0.8.2-beta).nds` or pass `SINNOH_ROM=/path/to/rom.nds`. The packer imports maps, battle backgrounds, Platinum day/night/battle/Frontier BGM, Sinnoh Badge Case art, and cross-zone hidden item data directly from that ROM at build time.

```sh
make 3ds-unwritten            # Vol. I and the internal base, then the Unwritten pak, ELF and CIA
make install-3ds-unwritten    # the same, then install over Wi-Fi
make 3ds-unwritten-cia        # pak, ELF and CIA from the current Unwritten base ROM
make 3ds-unwritten-elf        # code only
make 3ds-unwritten-debug      # debug ELF for the testbed
```

The CIA is `build/cia-variants/unwritten/unwritten.cia`.

## How it is built

The packer layers campaign content over the internal base ROM.

1. `tools/unwritten/build_unwritten_pak.py` takes the finished Unwritten base ROM and appends the Black maps, scripts, text and trainers that Act I needs. Black's ids move to free ranges defined in [`unwritten_layout.py`](../../tools/unwritten/unwritten_layout.py) and [`unwritten_bw1_offsets.h`](../../compat/unwritten/src/unwritten_bw1_offsets.h).
2. [`compat/unwritten/`](../../compat/unwritten/README.md) extends `compat/boundless-b2/` with the campaign, the Act I script commands and the save slots.
3. `tools/unwritten/build_unwritten_cia.py` packages both with the Unwritten title ID.

A change to Vol. I, the Unwritten base or `compat/boundless-b2/` therefore reaches Unwritten too. Before you edit shared code, read [why Black 2 ids mean something else in Act I](../internals/03_3ds-port-and-patches.md#non-negotiable-invariants).

## Data

`data/unwritten/` holds the specs. `make validate-unwritten` checks them against the C tables and the Unwritten base data without a ROM, and CI runs the same check.

| Files | Contents |
| --- | --- |
| `level_curve.json`, `curriculum.json` | Level caps for each act and what each Act I leader teaches |
| `bw1_*.json`, `act_one_trainers.json`, `field_events.json` | Act I encounters, trainers, gifts, pickups, maps and events |
| `bw2_trilogy_overlay.json`, `johto_trilogy_overlay.json` | Encounter and boss changes on top of Unwritten base for Acts II and III |
| `trainer_teams.json`, `mega_stones.json`, `statics.json` | Teams, Mega Stones and one-time encounters across the acts |
| `trilogy_dex_manifest.json` | Where every species can be found |
| `route_tactics.json`, `progression_policy.json` | Challenge tactics, and reviewed odds of catching an answer to each early boss |

The rules these files follow are in [the Unwritten doctrine](DOCTRINE.md). After an edit, rebuild the guide's copies with the exporters in `tools/unwritten/`. To test in the emulator, see [Unwritten testing](../internals/06_testing.md#unwritten).
