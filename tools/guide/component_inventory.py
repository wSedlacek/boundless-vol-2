"""Inventory guide UI sources and repeated markup, including generated HTML producers.

Run python3 tools/guide/component_inventory.py to refresh build/components.md.
Pattern matches are review candidates. They include intentional uses of shared CSS.
"""
from collections import defaultdict
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'web/src'
TAG = re.compile(r'<([a-zA-Z][\w.-]*)\b((?:=>|[^<>]){0,2400}?)\s*/?>')
DOM_ELEMENT = re.compile(r"""\.createElement\(\s*['"`]([a-z][\w-]*)['"`]""")
DOM_CLASS = re.compile(r"""\.(?:className\s*=|classList\.add\()\s*['"`]([^'"`\n]+)""")
MOUNT = re.compile(r'\b(?:mount|hydrate)\(\s*([A-Z]\w*)\s*,')
CONTROL = re.compile(r'(?:^|\.)(?:Button|Input|Select|Checkbox|Switch|RadioGroup|Toggle|Tabs|Dialog|Progress|Table|SearchField|SegmentedControl|NativeSelect|DialogShell|ActionDialog)(?:\.|$)')
CONTROL_FAMILY = {
    'nativeselect': 'select', 'searchfield': 'input', 'segmentedcontrol': 'radiogroup',
    'dialogshell': 'dialog', 'actiondialog': 'dialog',
}
NATIVE = {'button','input','select','dialog','table','progress','textarea','details','nav','header'}
CLASS = re.compile(r'''\bclass(?:Name)?\s*=\s*["'`]([^"'`\n]+)''')
DEFINITION = re.compile(r'(?:function\s+|\{#snippet\s+|def\s+)([\w$]+)\(')
FAMILIES = {
    'Page titles and section headers': 'header|head|title|heading|kicker|topbar|eyebrow|section-head',
    'Navigation and tabs': 'nav|tabs?|seg|switcher|breadcrumb|journey|pager',
    'Choices and filters': 'choice|filter|select|toggle|sort|search|picker|combobox',
    'Actions and progress': 'btn|button|action|check|trk|track|progress|meter|bar',
    'Tags and indicators': 'badge|pill|tag|chip|status|indicator|label|flag|count',
    'Collections and data': 'row|list|grid|table|cell|tile|card|entry|panel|strip',
    'Form fields': 'input|field|form|radio|option|textarea|slider',
    'Feedback and loading': 'skeleton|placeholder|alert|toast|notice|empty|error|loading|spinner|warning',
    'Overlays': 'dialog|modal|drawer|popover|sheet|tooltip|overlay|menu',
    'Pokémon and type icons': 'mon|pokemon|dex|sprite|spr|type|types|t-img|portrait|art',
    'Combat and stats': 'stat|stats|move|mv|ability|ab|item|weak|roster|team|party|level|lv|boss|rival|trainer|battle|scout',
    'Walkthrough': 'gift|starter|story|beat|event|stage|chapter|legend|static|enc|encounter|route|spread|milestone',
    'Maps': 'atlas|map|pin|warp|zone|floor|area|legend',
}


def inventory():
    output = ['# Web component inventory', '', 'Locations are relative to the repository root. Repeated patterns include variants and intentional reuse.']
    components = sorted(SRC.rglob('*.svelte'))
    sources = sorted(p for p in SRC.rglob('*') if p.suffix in ('.ts', '.svelte') and 'generated' not in p.parts)
    sources += sorted((ROOT / 'tools/guide').rglob('*.py')) + sorted((ROOT / 'web').glob('*.html'))
    sources += sorted((ROOT / 'tools/unwritten').glob('export*.py'))
    groups = defaultdict(list)
    for p in components:
        groups[p.parent.relative_to(SRC)].append(p.name)
    output.append(f'\n## Svelte files ({len(components)})')
    for group, names in groups.items():
        output.append(f'\n- {group} ({len(names)}) — {", ".join(names)}')
    patterns = defaultdict(list)
    renderers = defaultdict(list)
    uses = defaultdict(list)
    controls = defaultdict(list)
    for p in sources:
        if p == Path(__file__).resolve() or p.name.startswith('test_'):
            continue
        name = p.relative_to(ROOT).as_posix()
        source = p.read_text()
        if p.suffix in ('.ts', '.svelte'):
            source = re.sub(r'^[ \t]*//[^\n]*|/\*\*.*?\*/', lambda m: '\n' * m[0].count('\n'), source, flags=re.M | re.S)
        if p.suffix in ('.svelte', '.html'):
            source = re.sub(r'<!--.*?-->', lambda m: '\n' * m[0].count('\n'), source, flags=re.S)
        lines = source.splitlines()
        for n, line in enumerate(lines):
            for method in DEFINITION.findall(line):
                if '#snippet' in line or re.search('render|markup|html|upgrade|create.*(?:card|row|panel|button)|build.*(?:card|row|panel|button)',method,re.I):
                    renderers[name].append(f'{method}:{n+1}')
        if p.suffix in ('.svelte', '.ts'):
            for regex, kind in ((MOUNT, 'Mount'), (DOM_ELEMENT, 'DOM'), (DOM_CLASS, 'Class')):
                for match in regex.finditer(source):
                    loc = f'{name}:{source.count(chr(10),0,match.start())+1}'
                    if kind == 'Mount':
                        uses[match[1]].append(loc)
                    elif 'stories' not in p.parts:
                        if kind == 'DOM' and match[1] in NATIVE:
                            controls[match[1]].append(f'createElement at {loc}')
                        for token in match[1].split():
                            if re.fullmatch(r'[\w-]+',token) and (kind == 'DOM' or '-' in token):
                                patterns[f'{kind} {token}'].append(loc)
        if p.suffix == '.svelte':
            # Exclude TypeScript generics and style selectors without losing line numbers.
            source = re.sub(r'<(script|style)\b.*?</\1>', lambda m: '\n' * m[0].count('\n'), source, flags=re.S)
        tags = []
        for match in TAG.finditer(source):
            tag, attrs = match.groups()
            if tag[0].isupper() and not p.suffix == '.svelte':
                continue
            if tag in ('script','style','svelte:head') or (p.suffix != '.svelte' and tag not in ('div','span','button','input','img','a','p','li','section','article','label','select','option','tr','td','th','i','b','strong','header','h2','h3','h4','h5','table','ul','ol','summary','details','aside','nav','small','footer','form','dialog','progress','svg')):
                continue
            loc = f'{name}:{source.count(chr(10),0,match.start())+1}'
            if tag[0].isupper():
                uses[tag].append(loc)
            if 'stories' in p.parts:
                continue
            tags.append((tag,loc))
            if tag in NATIVE:
                patterns['Native '+tag].append(loc)
                controls[tag].append(f'{tag} at {loc}')
            elif CONTROL.match(tag):
                control = tag.split('.')[0].lower()
                family = CONTROL_FAMILY.get(control, control)
                controls[family].append(f'{tag} at {loc}')
            classes = CLASS.search(attrs)
            if classes:
                for token in classes[1].split():
                    if re.fullmatch(r'[\w-]+',token) and '-' in token:
                        patterns['Class '+token].append(loc)
        for i in range(len(tags)-4):
            pattern = ' '.join(t[0] for t in tags[i:i+5])
            if len(set(pattern.split())) >= 3:
                patterns['Structure '+pattern].append(tags[i][1])
    output.append('\n## Component use sites by tag')
    output.append('\nNames reflect local template tags and explicit component mounts, including aliases.')
    for tag, locations in sorted(uses.items()):
        live = [loc for loc in locations if '/stories/' not in loc]
        demos = len(locations) - len(live)
        output.append(f'\n- {tag} ({len(live)} application, {demos} examples) — {", ".join(locations)}')
    output.append('\n## Native, scripted and component controls by family')
    for family, sites in sorted(controls.items()):
        output.append(f'\n### {family} ({len(sites)})\n')
        output.extend(f'- {site}' for site in sites)
    output.append('\n## Render functions and snippets')
    for name, methods in renderers.items():
        output.append(f'\n- {name} — {", ".join(methods)}')
    duplicates = {k:v for k,v in patterns.items() if len(v)>1}
    output.append('\n## Similar implementations by family')
    for family, words in FAMILIES.items():
        keys = sorted(k[6:] for k in patterns if k.startswith('Class ') and re.search(r'(?:^|-)('+words+r')(?:-|$)',k[6:]))
        output.append(f'\n### {family}\n')
        for key in keys:
            output.append(f'- {key} — {", ".join(patterns["Class "+key])}')
    output.append('\n## Repeated classes, native controls and structural sequences')
    for key, locations in sorted(duplicates.items(), key=lambda pair:(pair[0].split()[0],-len(pair[1]),pair[0])):
        output.append(f'\n- {key} ({len(locations)}) — {", ".join(locations)}')
    path = ROOT / 'build/components.md'
    path.parent.mkdir(exist_ok=True)
    path.write_text('\n'.join(output)+'\n')
    print(f'{len(components)} Svelte files, {sum(map(len,renderers.values()))} renderer or snippet candidates, {len(duplicates)} recurring patterns')
    for key,locs in sorted(duplicates.items()):
        if key.startswith('Native '):
            print(key,len(locs))
    print(path)


if __name__ == '__main__':
    inventory()
