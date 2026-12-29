"""Compare candidate learnsets in RAM. Run from repo root with PYTHONPATH=."""
import argparse
from collections import defaultdict
from types import SimpleNamespace

from ndspy.narc import NARC
from ndspy.rom import NintendoDSRom

from tools.unwritten.audit_base_design import spec
from tools.unwritten.base_balance import pools
from tools.unwritten.base_journey import opening
from tools.unwritten.base_lib import BB2Lookup, TR3D_FILE_IDX, parse_tr3d_table, patch_learnset
from tools.unwritten.base_preparation import capture_moves


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', help='Compiled Unwritten base ROM for this revision')
    args = parser.parse_args()
    rom = NintendoDSRom.fromFile(args.rom)
    lut = BB2Lookup(rom)

    def narc(path):
        return NARC(rom.getFileByName(path))

    personal, moves = narc('a/0/1/6'), narc('a/0/2/1')
    spreads = parse_tr3d_table(narc('a/0/9/2').files[TR3D_FILE_IDX])
    trainers = {t['id']: t for region in ('unova', 'routes')
                for t in spec('trainers_' + region)['trainers']}
    audit = SimpleNamespace(lut=lut, catches=defaultdict(list))
    areas = spec('checkpoints')['windows'][0]['grass']
    for group in pools(spec('encounters')['locations'], narc('a/1/2/7'), personal):
        audit.catches[group[0].eid].extend(group)

    wooloo = ('Wooloo', 'Double Kick', 13)
    purrloin = ('Purrloin', 'Snarl', 11)
    early_pair = [('Wooloo', 'Double Kick', 10), ('Purrloin', 'Snarl', 9)]
    print('Starter Mode Wipes Deathless Total_losses Worst_quartile_mean Losses_by_trainer')
    for changes in ([], [wooloo], [purrloin], [wooloo, purrloin], early_pair):
        learnsets = narc('a/0/1/8')
        print(changes or 'Baseline')
        for species, move, level in changes:
            idx = lut.rom_species(species)
            raw = patch_learnset(learnsets.files[idx], [dict(level=level, move=move)],
                                 lut, moves, tuple(personal.files[idx][6:8]))
            learnsets.files[idx] = raw
            for cap in (13, 14):
                print(species, cap, [lut.move_names[i] for i in capture_moves(raw, cap)])
        for row in opening(audit, trainers, personal, learnsets, moves, areas, spreads):
            print(row['starter'], row['mode'], row['wiped'], row['deathless'],
                  sum(row['losses'].values()), row['worst_quartile_mean'], row['losses'])


if __name__ == '__main__':
    main()
