"""Castelia's pedestrian map. Coordinates follow street order, not walking distance."""
from collections.abc import Callable

# These colors are shared by the building signs and directory swatches.
COLORS = {
    'B1': '#b43a4b', 'B2': '#7650b6', 'B3': '#7950ac', 'B4': '#a05d38',
    'B5': '#a55820', 'B6': '#aa5c24', 'B7': '#3563ad',
    'W1': '#7650b6', 'W2': '#7650b6', 'W3': '#bc3a50',
    'N1': '#246797', 'N2': '#18785e', 'N3': '#127367', 'SKY': '#127367',
    **{f'P{i}': '#146789' for i in range(1, 6)},
}

_DEFS = """
<defs>
  <linearGradient id="cm-sky" x2="0" y2="1">
    <stop stop-color="#423666"/><stop offset=".52" stop-color="#b06379"/><stop offset="1" stop-color="#efac78"/>
  </linearGradient>
  <linearGradient id="cm-bay" x2="0" y2="1">
    <stop stop-color="#164560"/><stop offset=".38" stop-color="#116085"/><stop offset="1" stop-color="#0a385b"/>
  </linearGradient>
  <radialGradient id="cm-light">
    <stop stop-color="#ffe7a0" stop-opacity=".58"/><stop offset="1" stop-color="#ffc164" stop-opacity="0"/>
  </radialGradient>
  <pattern id="cm-windows" width="12" height="16" patternUnits="userSpaceOnUse">
    <path fill="#94c6eb" opacity=".35" d="M2 2h5v7H2z"/>
    <path fill="#ffda89" opacity=".82" d="M2 12h5v3H2z"/>
  </pattern>
  <pattern id="cm-paving" width="22" height="22" patternUnits="userSpaceOnUse">
    <path d="M22 0H0V22" fill="none" stroke="#95a2c8" opacity=".12" stroke-width="2"/>
  </pattern>
  <pattern id="cm-ripples" width="97" height="45" patternUnits="userSpaceOnUse">
    <path d="M4 4h22m4 0h8m19 14h22m-56 9h16m23 8h8" fill="none" stroke="#78daea" opacity=".28" stroke-linecap="round" stroke-width="2.5"/>
  </pattern>
  <g id="cm-tree">
    <ellipse cy="10" rx="13" ry="6" fill="#0c192c" opacity=".65"/>
    <path d="M0 0V12" stroke="#ad7760" stroke-width="5"/>
    <path d="M0-17Q14-15 14-1Q14 10 0 9Q-15 10-14-3Q-12-16 0-17" fill="#12515a" stroke="#162b43" stroke-width="2"/>
    <path d="M-13-3Q-9-22 5-15L11-8L7-5L2-7L-4-1Z" fill="#309583"/>
    <path d="M-8-9l6-5 5 1" fill="none" stroke="#74c699" stroke-width="3"/>
  </g>
  <g id="cm-lamp">
    <path d="M0 9V-6M-4 9H4" stroke="#16233b" stroke-width="4"/>
    <circle cy="-7" r="19" fill="url(#cm-light)"/>
    <circle cy="-7" r="4" fill="#ffedab"/>
  </g>
  <g id="cm-boat">
    <path d="M-12-20H12V9L0 26L-12 9Z" fill="#072b47" transform="translate(4 4)"/>
    <path d="M-12-20H12V9L0 26L-12 9Z" fill="#f9edc8" stroke="#17375b" stroke-width="2"/>
    <path d="M-8-16H8V9L0 18L-8 9Z" fill="#c86751"/>
    <rect x="-7" y="-10" width="14" height="17" rx="3" fill="#fff4d7"/>
    <path d="M-5 1H5" stroke="#31597b" stroke-width="5"/>
  </g>
</defs>"""


def _use(name: str, x: int, y: int) -> str:
    return f'<use href="#cm-{name}" x="{x}" y="{y}"/>'


def _caption(x: int, y: int, text: str, size: int = 15, color: str = '#fff9e8') -> str:
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-weight="800" font-size="{size}" '
            f'fill="{color}" stroke="#111d35" stroke-width="5" stroke-linejoin="round" '
            f'paint-order="stroke">{text}</text>')


def _sign(code: str, x: int, y: int) -> str:
    w = 54 if code == 'SKY' else 40
    return (f'<g transform="translate({x} {y})"><g class="cm-sign">'
            f'<rect x="{-w//2}" y="-14" width="{w}" height="28" rx="8" fill="{COLORS[code]}" '
            'stroke="#fff5d8" stroke-width="2"/>'
            f'<text y="6" font-size="17" font-weight="900" fill="white" text-anchor="middle">{code}</text></g></g>')


def _building(code: str, x: int, y: int, name: str, width: int, city_node: Callable[[str], str]) -> str:
    """Draw a facade with its sign centered above the entrance."""
    half = width // 2
    roof = COLORS[code]
    gate = code in ('N3', 'SKY')
    facade = '#a6b5ce' if gate else '#d1b299' if code in ('B4', 'B5', 'B6') else '#96a4c2'
    parts = [city_node(code), f'<g transform="translate({x} {y})">',
             f'<rect x="{-half+3}" y="-22" width="{width}" height="61" rx="6" fill="#101c33"/>',
             f'<rect class="cm-wall" x="{-half}" y="-27" width="{width}" height="59" rx="4" fill="{facade}" stroke="#19283e" stroke-width="3"/>',
             f'<path d="M{-half} 24h{width}v7h-{width}Z" fill="#526080"/>',
             f'<path d="M{-half} 0v-20l8-12h{width-16}l8 12V0Z" fill="{roof}" stroke="#1c263f" stroke-width="2"/>',
             f'<path d="M{-half+3}-20h{width-6}M{-half+9}-30h{width-18}" stroke="#fff" opacity=".4" stroke-width="3"/>',
             f'<path d="M{-half} 0h{width}" stroke="#293248" stroke-width="5"/>']
    for side in (-1, 1):
        for i in range(16, half-9, 13):
            left = i if side > 0 else -i-9
            parts.append(f'<rect x="{left}" y="7" width="9" height="14" rx="1" fill="#ffe2a4" stroke="#405372" stroke-width="2"/>')
    if gate:
        arrow = 'M-9 24l9-8 9 8' if code == 'N3' else 'M-3 12l8 8-8 8'
        parts.append('<path d="M-18 32V17a18 18 0 0 1 36 0v15" fill="#16263b" stroke="#d6e7dd" stroke-width="3"/>'
                     f'<path d="{arrow}" stroke="#70e6c7" fill="none" stroke-width="4"/>')
    else:
        parts.append('<path d="M-10 31V9h20v22" fill="#294664" stroke="#49627c" stroke-width="3"/>'
                     '<path d="M-6 20v-8H6v8M0 20v11" fill="#87c9de" stroke="#bad3db" stroke-width="1.5"/>')
    if code in ('B7', 'W1', 'W2'):
        # Penthouse windows rise behind the street-level sign.
        parts.insert(2, f'<path d="M-28-26v-20h56v20" fill="#7792ae" stroke="#203555" stroke-width="3"/>'
                        '<path d="M-22-38h44" stroke="#ffe2a4" stroke-width="6" stroke-dasharray="7 5"/>')
    if code == 'B1':
        parts.insert(2, '<path d="M-34-25L0-48L34-25Z" fill="#e36557" stroke="#492e49" stroke-width="3"/>')
    if code in ('B4', 'B5'):
        parts.append(f'<path d="M{-half} 3h{width}" stroke="#fff0cc" stroke-width="9" stroke-dasharray="7 6"/>')
    if code in ('W3', 'B1'):
        for offset in (-half+13, half-13):
            parts.append(f'<g transform="translate({offset} -10)"><circle r="7" fill="#fff5d9"/><path d="M-7 0H7" stroke="#a13345" stroke-width="3"/><circle r="3" fill="white" stroke="#a13345" stroke-width="2"/></g>')
    parts += [_sign(code, 0, -13), '</g>', _caption(x, y+51, name), '</g>']
    return ''.join(parts)


def render_castelia(city_node: Callable[[str], str]) -> str:
    parts = ['<svg class="castelia-svg" viewBox="0 0 840 698" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Castelia City streets and piers">',
             _DEFS, '<rect width="840" height="698" fill="#243653"/>',
             '<rect width="840" height="197" fill="url(#cm-sky)"/>',
             '<circle cx="103" cy="63" r="28" fill="#ffe3ad"/>']
    # Layered waterfront skyline, with repeating window lights.
    for x in range(0, 840, 28):
        h = 58 + (x * 13 % 83)
        parts.append(f'<rect x="{x}" y="{182-h}" width="29" height="{h}" fill="#504c74"/>')
    for x, h in [(0,95),(47,68),(94,87),(141,145),(188,114),(235,72),(282,100),
                 (329,82),(376,96),(423,109),(470,77),(517,82),(564,99),(611,124),(658,89),(705,150),(752,111),(799,74)]:
        parts.append(f'<g transform="translate({x} {183-h})"><path d="M21 0v-19" stroke="#253451" stroke-width="3"/>'
                     f'<rect x="8" y="-7" width="30" height="9" fill="#26324f"/><rect width="46" height="{h}" fill="#253450"/>'
                     f'<rect x="4" y="5" width="37" height="{h-12}" fill="url(#cm-windows)"/></g>')
    parts += ['<path d="M0 169Q420 114 840 169V555H0Z" fill="#293f57"/>',
              '<rect y="170" width="840" height="377" fill="url(#cm-paving)"/>']
    roads = ['M420 0V188', 'M0 537H840'] + [f'M420 181L{x} 264V537' for x in (105,315,525,735)]
    for color, width in [('#13233b', 44), ('#8294a6', 39), ('#51617a', 32)]:
        parts.append(f'<path d="{" ".join(roads)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')
    parts.append(f'<path d="{" ".join(roads)}" fill="none" stroke="#e4c38a" stroke-opacity=".75" stroke-width="2.5" stroke-dasharray="10 9"/>')
    for x in (105,315,525,735):
        parts.append(f'<path d="M{x-14} 509h28" stroke="#d2dae0" stroke-width="10" stroke-dasharray="3 3"/>')
        for sign in (-1,1):
            parts += [_use('tree', x+sign*37, 400), _use('lamp', x+sign*32, 503)]
    for x in (26,58,90,155,188,652,685,750,782,814):
        parts.append(_use('tree', x, 190))
    for x in (46,792):
        for y in (437,470,500):
            if x == 792 and y > 437:
                continue
            parts.append(_use('tree',x,y))
    for x in (210,420,630):
        parts += [_use('tree',x-17,403),_use('tree',x+17,403)]
    parts += ['<circle cx="420" cy="181" r="64" fill="#718198" stroke="#192c45" stroke-width="5"/>',
              '<circle cx="420" cy="181" r="54" fill="none" stroke="#a8b8c6" stroke-width="3" stroke-dasharray="3 6"/>',
              '<ellipse cx="420" cy="185" rx="38" ry="29" fill="#17688e" stroke="#263950" stroke-width="5"/>',
              '<ellipse cx="420" cy="180" rx="38" ry="28" fill="#41bcd7" stroke="#dfded1" stroke-width="5"/>',
              '<ellipse cx="420" cy="181" rx="26" ry="17" fill="none" stroke="#acebed" stroke-width="3"/>',
              '<path d="M420 181V143M398 178Q400 139 420 170Q441 139 443 178M408 183Q410 161 420 176Q431 161 433 183" fill="none" stroke="#ecffff" stroke-width="4" stroke-linecap="round"/>',
              _caption(420,235,'Central Plaza',17), _caption(420,117,'North Blvd',14)]
    for x, street in zip((105,315,525,735), ('Gym St','Narrow St','Mode St','Castelia St')):
        parts.append(_caption(x,279,street,17,'#ffdd90'))
    buildings = [
        ('N3',420,47,'Route 4 Gate ↑',134), ('N1',282,130,'Name Rater',122), ('N2',558,130,'Fanatic',122),
        ('B2',48,339,'Medals',78), ('B1',162,339,'Gym',80), ('B3',258,339,'Arcade',78),
        ('B4',372,339,'Café',78), ('B5',468,339,'Cones',78), ('B6',582,339,'Studio',78),
        ('B7',792,339,'Game Freak',78), ('W1',210,452,'Passerby HQ',126),
        ('W2',420,452,'Battle Co.',126), ('W3',630,452,'Poké Center',126), ('SKY',786,495,'Skyarrow →',82),
    ]
    for building in buildings:
        parts.append(_building(*building, city_node))
    # The three Harlequin stops share gold number plates with the hunt start.
    for n, (x, y) in enumerate(((19, 314), (158, 427), (368, 427)), 1):
        parts.append(f'<g pointer-events="none"><circle cx="{x}" cy="{y}" r="13" fill="#ffcf54" stroke="#46334a" stroke-width="3"/>'
                     f'<text x="{x}" y="{y+5}" fill="#24243a" font-size="15" font-weight="900" text-anchor="middle">{n}</text></g>')
    parts += [city_node('START'), '<rect x="343" y="519" width="154" height="35" rx="17" fill="#ffcf54" stroke="#493449" stroke-width="3"/>',
              '<text x="420" y="542" text-anchor="middle" font-size="16" font-weight="900" fill="#24243a">Hunt start</text></g>',
              '<rect y="562" width="840" height="136" fill="url(#cm-bay)"/>',
              '<rect y="562" width="840" height="136" fill="url(#cm-ripples)"/>',
              '<path d="M0 561H840" stroke="#cfaa75" stroke-width="6"/>']
    for x in (16,151,185,318,333,507,522,655,689):
        parts.append(_use('lamp', x, 553))
    for x in (167,335,505,673):
        parts.append(_use('boat',x,610 if x in (167,505) else 632))
    for i, name in enumerate(('Liberty','Unity','Prime','Cruise','Thumb'), 1):
        code = f'P{i}'
        x = 84 + (i-1)*168
        parts += [city_node(code), f'<g transform="translate({x} 560)">',
                  '<path d="M-49 0v88h98V0" fill="#835951" stroke="#16394f" stroke-width="5"/>',
                  '<path d="M-46 0v81h92V0" fill="#bb8965" stroke="#efbd83" stroke-width="3"/>',
                  '<path d="M0 5v74" stroke="#9c7058" stroke-width="88" stroke-dasharray="2 8"/>',
                  '<path d="M-46 9v70M46 9v70" stroke="#523c42" stroke-width="7" stroke-dasharray="7 27"/>',
                  _sign(code,0,28), _caption(0,65,name,16), '</g></g>']
    parts.append('<text x="420" y="683" fill="#a7e2ec" text-anchor="middle" font-weight="800" font-size="15" letter-spacing="6">CASTELIA BAY</text></svg>')
    return ''.join(parts)
