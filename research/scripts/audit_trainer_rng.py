"""Check Law 14 in base trainer specs, including inline Challenge parties."""
import json
from pathlib import Path

from tools.unwritten.base_lib import BANNED_ITEMS, BANNED_MOVES, VOL2_DATA_DIR, challenge_team, norm_key


def main():
    items = {norm_key(name) for name in BANNED_ITEMS}
    moves = {norm_key(name) for name in BANNED_MOVES}
    teams = slots = violations = 0
    for region in ("unova", "johto", "routes"):
        path = Path(VOL2_DATA_DIR) / f"trainers_{region}.json"
        trainers = json.loads(path.read_text())["trainers"]
        variants = [challenge_team(t) for t in trainers if t.get("challenge")]
        for trainer in trainers + variants:
            teams += 1
            for mon in trainer["pokemon"]:
                slots += 1
                item = mon.get("item") or ""
                flagged = [item] if norm_key(item) in items else []
                flagged.extend(move for move in mon.get("moves", []) if norm_key(move) in moves)
                for entry in flagged:
                    violations += 1
                    print(f"{path.name} tr_{trainer['id']} {trainer.get('mode', 'Normal')} {mon['species']}: {entry}")
    print(f"Law 14: {teams:,} parties, {slots:,} slots, {violations} violations")
    print("Run make validate-unwritten-base for ROM and facility checks.")
    return int(bool(violations))


if __name__ == "__main__":
    raise SystemExit(main())
