---
name: storytelling
description: Author, revise, play through or critique Boundless Black 2 Vol. III story scenes. Use for a single line, an Act or the trilogy. Direct a cast with time-limited memories, test choices and payoffs, edit dialogue independently, and verify Gen 5 staging and gameplay.
---

# Vol. III storytelling

Read [the relay protocol](references/scene-protocol.md) and [role prompts](references/agent-prompts.md) before performing a scene. Read [production rules](references/staging.md) before changing dialogue, staging or scripts. Consult `.agents/skills/de-aify-prose/SKILL.md` before drafting or polishing. Keep drafts and clips in ignored `build/`.

## Start with the player

Use `.venv/bin/python3 tools/story/story_bible.py list-scenes`. Take the order and routes from the timeline. For a short edit, read the preceding exchange and next consequence. For a campaign, follow each thread from its first clue to the last scene that uses it. Play each ending from the same decision. Only the refusal ending continues to the Kanto challenges.

1. Read `scene-brief <id>` as Stage Manager. Establish what the player expects, what each participant wants now, what gets in the way and what changes. Keep the turning point in `dramatic_turn`. An ordinary encounter can turn on a practical detail. A scene can earn its place by giving the player a rest.
2. Respect the charter. Leave `baseline` scripts alone. For `modify`, inspect the ROM anchor, change budget, protected lines and follow-on script. A hook-only scene has no dialogue budget. For `new`, verify the real stage before choosing gestures or entrances.
3. Run the ensemble. The Stage Manager coordinates one Director, one Narrator, each participating Character and a separate Story Editor. Use the host's subagent tools. When slots are limited, work in batches and perform remaining roles separately using their own packets. Keep editorial context out of actor sessions. Start a fresh actor when the route, time or version of a person changes.
4. At a reunion, betrayal, revelation or ending, try distinct approaches to the turning beat. For example, let the apology come first, let a practical problem interrupt it, or let a gesture invite it. Keep outcomes and change budgets fixed. Give the Editor the playable versions without authors' explanations. Pick one and revise it in the original voice. Skip alternatives for routine directions.
5. Test the scene without the brief. What would a player infer? What would they try next? Have the Editor point to an actual line, action or pause for each concern. Protect distinctive awkwardness, jokes and deliberate echoes. Return only disputed beats to their authors.
6. Persist approved dialogue, personal memories and thread anchors. Check downstream scenes on each reachable path. Run the production checks in the protocol. Report which parts were read, compiled and watched.

## What belongs on screen

- Keep Hilbert and Rosa voiceless. Let them choose, move, wait, offer something or turn away. Let others respond to what they can see. Never comment on their silence. Let Hilbert test physical evidence and Rosa take the first step when that fits the moment.
- Use movement or a visible reaction first. A black box can show a detail too small for the sprite, including a thumb catching in a scratch. Cut the box if the player already saw it. Spoken words belong in actor balloons.
- Match the existing prefix convention and use `[ROSA]` and `[HILBERT]` for player names. Check 34 characters per line with seven-character names. Preserve required closing controls, menu clearance, and key waits. No double, em or en dashes in game text.
- Keep script keys, aliases, branch conditions, exits, stays, and battle hooks intact during a prose pass. Scene JSON feeds the game directly through `tools/vol3/story_dialogue.py`. An exported sketch is only a review aid.
