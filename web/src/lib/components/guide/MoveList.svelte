<script lang="ts">
  import type { BattleMove } from './battle-moves';
  import { MOVES } from '$lib/data';
  import { battleMoveList, battleMoveRow, renderBattleMove } from './battle-moves';

  let { moves, types }: { moves: readonly (number | BattleMove)[]; types: readonly number[] } = $props();

  function renderMoves(node: HTMLElement) {
    node.innerHTML = battleMoveList(
      moves.map((move) =>
        typeof move === 'number' ? renderBattleMove(move, MOVES[move], types, false) : battleMoveRow(move),
      ),
    );
  }
</script>

<div class="contents" {@attach renderMoves}></div>
