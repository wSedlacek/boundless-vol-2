# Gym Guide / tips proposal (#91)

**Implementation update, 16 December 2026.** All 16 gym briefings and the second Skyla line were rewritten and compiled. The validator checks tactical keywords and limits team spoilers. In-game rendering and player understanding remain unobserved. See [P3 follow-up](../legacy_research/P3_FOLLOW_UP.md).

Research date: 2026-12-15. De-spoiler + Redux-engine pass for `data/redux/dialogue_hints.json` / in-game briefings. Grounded in [REDUX_VS_LEGACY_COMPARISON.md](../legacy_research/REDUX_VS_LEGACY_COMPARISON.md) priority **#6** and [BOSS_DOSSIER_AI_NOTES.md](../legacy_research/BOSS_DOSSIER_AI_NOTES.md).

## Problem

Current Gym Guide / briefing text sometimes:

1. Dumps **full rosters** (e.g. Jasmine listing all six mons).
2. Breaks character with **meta system tips** (encounter % changelog voice on Cheren’s guide).
3. Underspecifies the **engine** Cascade AI will actually play (hazards, pivots, Tailwind).

Players already have **Battle Scan** in combat — guides should foreshadow **strategy**, not spreadsheet the fight.

## Target pattern (XY Legacy)

Teach theme / lead pressure / ace fantasy / 2–3 approaches; keep twists discoverable.

## Proposed template (per gym)

```text
[Leader] likes [engine in plain words].
Watch for [lead or hazard/pivot beat].
Their ace leans on [one fantasy].
Try [answer A], [answer B], or [answer C].
(Optional) Berries/TMs: [shop window], not a shopping list dump.
```

### Examples (draft — not yet written into `dialogue_hints.json`)

| Gym | Draft tip |
| --- | --- |
| **Cheren** | “Cheren builds momentum with Work Up, then hits hard with Normal moves. Bring Fighting or Rock answers, and don’t let his ace snowball.” |
| **Roxie** | “Roxie loves poison spikes and payoff moves once you’re poisoned. Pack a poison absorber or cleric, and pressure her before Venoshock lines up.” |
| **Elesa** | “Elesa’s crew pivots with Electric moves and surges when the field favors them. Ground types and bulky resists break the chain.” |
| **Skyla** | “Skyla revs up Tailwind and goes for a flying blitz. Slow them down with Rock, Electric, or priority, and watch the late ace.” |

## Edit rules for `dialogue_hints.json`

1. Remove fourth-wall encounter-rate / patch-note voice.
2. Replace verbatim 6-mon lists with engine + ace fantasy.
3. Keep Mega / gimmick **named** when it is the exam (Burgh Mega Scizor) but avoid listing every teammate.
4. Align shop hints with [ECONOMY_STATUS_AND_SETUP_AUDIT.md](../legacy_research/ECONOMY_STATUS_AND_SETUP_AUDIT.md).
5. Challenge: optional second line — “On Challenge, expect a larger or sharper team — same rules.”

## Acceptance

- Blind-friendly: player can name the **gimmick** after reading the tip.
- No complete roster spoiler for Johto/Unova gyms.
- PWA boss dossier matches the same template ([BOSS_DOSSIER_AI_NOTES.md](../legacy_research/BOSS_DOSSIER_AI_NOTES.md)).
