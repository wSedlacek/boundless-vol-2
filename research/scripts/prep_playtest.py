"""Three-stage local log for first-time players. No strategy prompts or future gym names."""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GYMS = [m['name'].split(' (')[0] for m in
        json.loads((ROOT / 'data/unwritten/base/curriculum.json').read_text())['milestones']
        if m['name'].endswith(' Gym)')]


def ask(prompt, minimum=None, maximum=None):
    while True:
        value = input(prompt + ' > ').strip()
        if minimum is None and value:
            return value
        if minimum is not None and value.isdecimal() and minimum <= int(value) <= maximum:
            return int(value)
        print('Enter a response.' if minimum is None else f'Enter a number from {minimum} to {maximum}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['entry', 'before', 'finish', 'report'])
    parser.add_argument('run', nargs='?', help='anonymous run code, one per new player')
    parser.add_argument('--directory', type=Path, default=ROOT / 'build/nds/blind-runs')
    args = parser.parse_args()
    root = args.directory
    if args.phase == 'report':
        counts = Counter()
        for file in root.glob('*/finish.json'):
            row = json.loads(file.read_text())
            counts[row['gym']] += 1
            print(json.dumps(row, ensure_ascii=False))
        print('Completed observations by gym', {gym: counts[gym] for gym in GYMS})
        return
    if not args.run or not args.run.isalnum():
        parser.error('Supply an anonymous alphanumeric run code')
    gym = input('Current gym leader > ').strip().title()
    if gym not in GYMS:
        parser.error('Unknown leader')
    folder = root / f'{args.run}-{gym}'
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / (args.phase + '.json')
    if dest.exists():
        parser.error('Already recorded. Keep the first observation for each player.')
    if args.phase == 'entry':
        row = dict(gym=gym, run=args.run, mode=ask('Difficulty'), starter=ask('Starter'),
                   build=ask('Build identifier'), entry_level=ask('Highest party level on first entry', 1, 100),
                   cash=ask('Cash on first entry', 0, 9999999))
    else:
        prev = folder / ('entry.json' if args.phase == 'before' else 'before.json')
        if not prev.exists():
            parser.error(f'Record {prev.stem} first')
        row = json.loads(prev.read_text())
        if args.phase == 'before':
            row['prediction'] = ask('Before choosing your first move, what do you expect and why?')
        else:
            row.update(outcome=ask('Outcome, including stops'), retries=ask('Retries', 0, 9999),
                       catch_up_minutes=ask('Total minutes spent catching up', 0, 99999),
                       berries=ask('Berry names and counts, or none'),
                       tool=ask('What did you actually use, if anything?'))
    with dest.open('x') as out:
        json.dump(row, out, indent=2, ensure_ascii=False)
    print('Saved', dest)


if __name__ == '__main__':
    main()
