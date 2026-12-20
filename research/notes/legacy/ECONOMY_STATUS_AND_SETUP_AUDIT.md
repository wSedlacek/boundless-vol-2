# Economy audit — status berries, herbs, setup sponsors

Research date: 2026-12-15. Structural scan of `data/redux/economy_marts.json` + `trainers_*.json`. **Not** a blind playtest of reachability or prices.

Addresses backlog items **#21, #22, #25** (partial).

## XY Legacy lesson (target pattern)

Updated trainer AI prioritizes **status** → sell **Lum/Sitrus** before the League spike ([BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md)). Boundless should keep **status answers** available before status-heavy bosses, and **setup sponsors** (Power Herb, etc.) before bosses that run charge moves / sun nukes the AI will actually fire ([TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8).

## Mart placement (Redux specialty clerks)

| Split / location (from mart JSON) | Status / setup items of interest |
| --- | --- |
| 0 Badges — Aspertia / Floccesy standard | Pecha |
| Early Town Specialty (Aspertia / Floccesy) | Pecha, Chesto |
| 1 Badge — Virbank / Castelia standard | Sitrus |
| **Virbank / Castelia Specialty** (`split` 1) | **Sitrus, Lum**, resist berries, Ability Capsule, early tactical TMs |
| Driftveil Specialty | White Herb, Mental Herb |
| **Mistralton Specialty** (`split` 5) | **Power Herb**, Heavy-Duty Boots, Safety Goggles, stones/shards |
| Opelucid / League Specialty | Focus Sash |
| Mall Nine Battle Clerk | Focus Sash (+ tactical gear) |

**Read:** Lum arrives with the **Virbank/Castelia specialty** counter (post–Gym 1 band), not only at League — better than “Snowbelle-only” for early status answers. **Power Herb is Mistralton-gated (pre-Skyla band)** — later than Heartfelt-style early setup enablement; fine if no early boss needs charge-move AI payoffs, a **gap** if we add Power Herb Solar Blade/Phantom Force engines before Split 5.

## Trainer held-item scan (Normal/Challenge specs)

Among `trainers_unova.json` / `trainers_johto.json` / `trainers_routes.json`:

| Item | Approx count on documented parties |
| --- | ---: |
| Sitrus Berry | ~90 |
| Lum Berry | ~14 |
| White Herb | ~7 |
| **Power Herb** | **0** |

**Gap vs research thesis:** Heartfelt Morty’s Power Herb Solar Blade/Phantom Force case study has **no Redux trainer mirror yet**. Cascade White AI will honor Power Herb two-turn nukes (+6 KO bonus) — we stock the mart before Skyla but **do not yet design bosses that use it**. Backlog **#26–#28 / #34** should add intentional Power Herb (or equivalent) engines on selected milestones after the Mistralton unlock, or move Power Herb earlier if we want pre-Skyla charge-move puzzles.

## Route AI flags

`trainers_routes.json`: vast majority `ai_flags = 7` (Basic|Strong|Expert pack in common Gen 5 encoding). Boss headers in Unova JSON often omit `ai_flags` in the spec file (engine/Challenge docs still assert Cascade White + `0x07` on bosses — see [MILESTONES_AND_BOSSES.md](../redux/MILESTONES_AND_BOSSES.md)).

## Follow-ups

1. Fill `status_berry_answers` / `held_items_marts` on each row in [boundless_prep_windows.json](boundless_prep_windows.json) using this mart map.  
2. Pick 2–3 post–Mistralton bosses for Power Herb engines (AI-aligned).  
3. EV/Power Item timing audit remains open (**#19–#20**).  
4. Playtest: can players afford Lum at Castelia specialty before Roxie/Burgh status spikes?
