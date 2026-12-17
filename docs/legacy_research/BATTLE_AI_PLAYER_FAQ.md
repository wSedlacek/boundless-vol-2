# What can an opponent predict?

## Can the opponent see the move I just selected?

The prediction hooks use battle state and moves the difficulty setting allows them to consider. They do not inspect your button choice. A switch into an immunity can look like a perfect read. Some switch and scoring decisions use random rolls, so repeating a turn can give a different result.

## Does difficulty change what the opponent knows?

| Mode | Moves the prediction hooks can consider |
| --- | --- |
| Easy | Moves already revealed in battle |
| Normal | Revealed moves and unrevealed moves that match the user’s type |
| Challenge | The full current moveset |

All three ignore moves with no PP remaining. Battle Scan lets you check the opponent’s moves and ability. In Normal and Challenge, plan around held berries and switching because you cannot use a bag cure in a trainer battle.

## How does the opponent estimate Speed?

The knockout forecast projects Speed after a boost. For example, a successful Aqua Step raises a Speed of 100 to 150. Against Speed 120, the forecast changes from two incoming hits to one. This estimate assumes the boost succeeds and ordinary Speed order applies. A miss, a blocked attack, priority or Trick Room can change the outcome.

See the [battle hooks](../../src/battle_ai.c), [policy functions](../../src/battle_ai_policy.c) and [host tests](../../tests/test_battle_ai_policy.py).
