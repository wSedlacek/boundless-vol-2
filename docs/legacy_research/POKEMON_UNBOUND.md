# Pokémon Unbound — Design Research for Boundless

Research date: 2026-12-15. Documentary review, not an emulator playtest or source-code audit. Unbound is an independent FireRed-based project by Skeli, not part of the Legacy series. The preserved creator description is versioned 2.1.1.1; community wiki pages may describe subsequent corrections. Do not assume every rule applies to every difficulty.

## What specifically stands out

### 1. Missions make optional content legible

The creator describes over 80 missions, with an in-game log tracking progress and individual collectathon items. This gives exploration explicit goals and a way to resume unfinished work. [Creator description, preserved by PokéROM Codex](https://pokeromcodex.notion.site/Unbound-081f9972dc5b4ee8b77ae7d2c343ca54).

**Boundless application:** prototype a small set of optional Johto/cameo objectives with visible requirements, progress, reward, and return location. Investigate BW2's Medal system before building a new quest framework. Measure whether players can resume a save after a week without consulting a walkthrough. This is a proposed adaptation, not an existing Boundless feature claim.

### 2. HM compatibility replaces occupying a moveslot

A party Pokémon can perform an HM it is capable of learning without having that move equipped. The postgame ADM further removes dependence on party HM compatibility. [Creator description](https://pokeromcodex.notion.site/Unbound-081f9972dc5b4ee8b77ae7d2c343ca54).

**Why interesting:** it preserves traversal progression while reducing the cost to battle-team composition. For Boundless, first audit current field-move behavior and badge checks; test each obstacle and story lock before changing permissions. An HM relearner alone does not establish equivalent behavior.

### 3. Difficulty and convenience have separate controls

The wiki lists distinct settings for puzzle difficulty, battle difficulty, item restrictions, EXP sharing/caps, team preview, cutscene skipping, quick HMs, and bag sorting. Difficulty increases have restrictions; unrestricted switching should not be assumed. [Settings reference](https://unboundwiki.com/game-mechanics/game-settings/).

**Boundless application:** evaluate which preferences can safely remain independent of the three battle presets. Start with presentation and repeat-play pacing. Boundless already documents Bag Auto-Sort, Battle Scan, and Battle Info; those are existing coverage, not new backlog items. Any rules change needs an explicit decision about Challenge and Nuzlocke guarantees.

### 4. One device grows from inspection into team preparation

The Stat Scanner exposes hidden stats and movesets. Its portable version requires 50 caught species, with Vanilla access delayed to postgame. The Basic Literacy mission's Notebook upgrades it to remote move teaching: tutor moves retain BP costs and relearning retains Heart Scale costs. A much later Black Trainer Card upgrade adds editing. [Stat Scanner reference](https://unboundwiki.com/items/key-items/stat-scanner/).

**Why interesting:** convenience can expand without making the underlying resource economy disappear. For Boundless, investigate read-only party IV/EV inspection first, then teaching directly from the existing in-game move browser while preserving costs and unlocks. The editor is a separate design decision; inspection does not require it.

### 5. Facilities provide different reasons to rebuild teams

Unbound has Battle Tower, Circus, Sands, and Mine with distinct rules, BP rewards, and nearby team-adjustment services. The Frontier includes tutors, a Nature changer, Hidden Power changes, and an EV service. [Frontier reference](https://unboundwiki.com/locations/battle-frontier/).

**Boundless application:** evaluate optional PWT/Subway formats and make preparation services discoverable nearby. Sanitizing opponent sets and designing distinct facility objectives are separate tasks; the current catalog already reports a facility-set sanitation pass.

### 6. Its hardest mode is deliberately outside our fairness target

The preserved creator introduction explicitly characterizes Insane as unfair and directs players seeking fair battles toward the separate Frontier Demo. [Creator description](https://pokeromcodex.notion.site/Unbound-081f9972dc5b4ee8b77ae7d2c343ca54).

**Boundless implication:** borrow objective tracking, convenience, and format variety selectively. Preserve Law 3's fairness constraints when designing new boss encounters; Unbound's maximum difficulty is not evidence that our main campaign should use asymmetric rules.

## Suggested evaluation order

1. Audit existing party-stat inspection and field-HM behavior to establish actual gaps.
2. Sketch a read-only stat view and cost-preserving move teaching from the existing move browser.
3. Prototype a few optional tracked objectives using existing BW2 systems where possible.
4. Blind-test discoverability and preparation time before expanding scope.

No mechanics were implemented by this research. See [the current feature catalog](../FEATURE_CATALOG.md) and [doctrine](../REDUX_PHILOSOPHY.md) before turning an idea into a requirement.
