"""Check repository Markdown links and reference claims without a ROM."""
from collections import Counter
from functools import cache
import json
from pathlib import Path
import re
import subprocess
from unicodedata import category
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


@cache
def headings(path):
    anchors = set()
    for title in re.findall(r'^#{1,6} (.+)', path.read_text(encoding='utf-8'), re.M):
        slug = ''.join(c for c in title.lower().replace(' ', '-')
                       if c in '-_' or category(c)[0] in 'LMN')
        anchor = slug
        i = 0
        while anchor in anchors:
            i += 1
            anchor = f'{slug}-{i}'
        anchors.add(anchor)
    return anchors


def check_links(path, text):
    for url in re.findall(r'\]\(([^\s)]+)\)', text):
        if re.match(r'[a-zA-Z][\w+.-]*:|//', url):
            continue
        name, _, fragment = unquote(url).partition('#')
        target = (path.parent / name).resolve() if name else path
        if not target.is_relative_to(ROOT) or not target.exists():
            yield f'missing target {url}'
        elif fragment and target.suffix == '.md' and fragment not in headings(target):
            yield f'missing heading {url}'


def check_registry_counts(text):
    base = ROOT / 'data/unwritten/base'
    for kind in ('moves', 'abilities'):
        data = json.loads((base / f'signature_{kind}.json').read_text())
        entries = data['signatures']
        row = next((line for line in text.splitlines() if line.startswith(f'| Signature {kind} |')), '')
        counts = Counter(entry['tier'] for entry in entries)
        if f'**{len(entries)}**' not in row or any(f'`{tier}` {n}' not in row for tier, n in counts.items()):
            yield f'stale signature {kind} totals'
    evolutions = json.loads((base / 'balance_species.json').read_text())['evolutions']
    if f'**{len(evolutions)}** evolution adjustments' not in text:
        yield 'stale evolution count'


def main():
    files = subprocess.check_output(['git', 'ls-files', '-z', '*.md'], cwd=ROOT).decode().split('\0')
    errors = []
    checked = 0
    for name in files:
        if not name or name.startswith(('3ds_port/', '.agents/skills/svelte-core-bestpractices/references/')):
            continue
        path = ROOT / name
        if not path.is_file():
            continue
        checked += 1
        text = path.read_text(encoding='utf-8')
        errors.extend(f'{name}: {error}' for error in check_links(path, text))
        if name == 'research/notes/audits/LEARNSETS_EVO_TRADES_AUDIT.md':
            errors.extend(f'{name}: {error}' for error in check_registry_counts(text))
        if name.startswith(('docs/nds/', 'docs/unwritten/', 'docs/internals/', 'docs/3ds/')):
            if re.search(r'\bVol\. (?:I/)?II\b', text):
                errors.append(f'{name}: retired edition in current guidance')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Checked local links in {checked} Markdown files and base registry counts.')


if __name__ == '__main__':
    main()
