# Cascade White 2

## What the sources establish

The [March 2026 announcement](https://www.reddit.com/r/PokemonROMhacks/comments/1rodagv/unova_has_never_looked_so_good_introducing/) describes a White 2 difficulty project and optional battle backgrounds. The [creator notes](../creator_callouts/other_tracked_hacks.md#cascade-white-2--white-2-trustypeaches-in-development) separate that announcement from playtest reports.

The [NDS importer](../../scripts/ingest_nds_roms.py) matches the local ROM by SHA-256. The project labels this copy `0.1.82`. The [comparison](../other_hacks/TRACKED_HACKS_FULL_REPORT.md) includes 813 trainer rows. The milestone filter selects 57, including seven double battles.

| Trainer | Party evidence |
| --- | --- |
| Cheren (`tr_0156`) | Oshawott, Snivy and Tepig carry Rindo, Occa and Passho Berries respectively. |
| Roxie (`tr_0157`) | Qwilfish holds Red Card and knows Toxic Spikes. Rotom carries Hex. |
| Burgh (`tr_0154`) | Kingler and Galvantula occupy the first two slots. Galvantula knows Electroweb and Sticky Web. |
| Elesa (`tr_0153`) | Plusle knows Fire and Grass Pledge. Minun knows Water Pledge and Fake Out. |

The [case studies](../../../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md) discuss how these combinations could play out.

## What remains unverified

These sources do not establish switch thresholds, move knowledge, command access or how ties are resolved. A player’s self-imposed level cap also cannot establish an engine rule. Record the build, difficulty, battle state and repeated choices when testing those claims.

See the [comparison](README.md#how-boundless-compares) for the separate Boundless implementation.
