"""Build full-page static / gift / trade spreads from map pins + scripted ROM events.

Curated CHAPTER_GIFT_PAGES keep author prose; everything else gets an auto spotlight
so specials never hide inside wild encounter tables.

Interior (modal-only) maps are processed too — pin anchors stay on the interior, while
full-page spreads and wild-table exclusions attach to the parent overworld zone.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Callable, Iterable


_STATIC_RE = re.compile(
    r'(?:Static|Gift|Starter):\s*(.+)$',
    re.IGNORECASE,
)
_SPECIES_LV_RE = re.compile(
    r'(?P<name>.+?)\s*\(Lv\.?\s*(?P<lv>\d+)\)',
    re.IGNORECASE,
)
_EGG_RE = re.compile(r'(?P<name>.+?)\s+Egg\b', re.IGNORECASE)
# "Foongus / Amoonguss Ambush", "Static: Electrode Ambush", etc.
_TRAILING_FLAVOR_RE = re.compile(
    r'\s+(?:Ambush|Encounter|Battle|Fight|Gift|Trade|Event)\s*$',
    re.IGNORECASE,
)
_BARE_SPECIES_RE = re.compile(
    r'^[A-Za-z][A-Za-z0-9\'\-\.]+(?:\s+[A-Za-z][A-Za-z0-9\'\-\.]+)?$'
)

# Curated lore & catching hooks for major Legendary static encounters so their
# full-page spreads read like an Official Strategy Guide instead of empty boilerplate.
LEGENDARY_LORE_HOOKS: dict[str, str] = {
    'cobalion': (
        'Static encounter on Route 13 (Lv 50). Bring False Swipe and Dusk or Timer Balls; '
        'if you knock it out or flee, it respawns at Lv 65 after the Hall of Fame.'
    ),
    'terrakion': (
        'Static encounter blocking the mountain path on Route 22. Bring status and a Fighting resist; '
        'if it faints, it respawns here at Lv 65 after the League.'
    ),
    'virizion': (
        'Static encounter on Route 11 near the forest stream. Watch for Giga Drain healing while lowering its HP; '
        'if defeated, it respawns at Lv 65 after the Hall of Fame.'
    ),
    'kyurem': (
        'Available in Giant Chasm’s inner cavern after you catch Reshiram or Zekrom atop Dragonspiral Tower. '
        'Catch it to pick up the DNA Splicers left nearby for Absofusion.'
    ),
    'reshiram': (
        'Bring the Light Stone from N’s Castle to the top of Dragonspiral Tower to start this encounter. '
        'Bring Ultra Balls and a Flash Fire or Dragon-resistant lead to soak its Fire and Dragon attacks.'
    ),
    'zekrom': (
        'Bring the Dark Stone from N’s Castle to the top of Dragonspiral Tower to wake Zekrom. '
        'A Ground type blocks its Electric moves while you lower its HP for Dusk or Timer Balls.'
    ),
    'latias': (
        'Appears in the Dreamyard ruins after you enter the Hall of Fame. '
        'Bring a status move and watch for Recover while chipping its HP down.'
    ),
    'latios': (
        'Appears in the Dreamyard ruins after the Hall of Fame. '
        'It hits hard on the special side, so a Steel or Dark wall helps stall safely into Timer Ball range.'
    ),
    'cresselia': (
        'Bring the Lunar Wing from Lentimas Town’s Strange House onto Marvelous Bridge to summon Cresselia. '
        'Its high defenses and Moonlight make Taunt or sleep/paralysis helpful before throwing Poké Balls.'
    ),
    'uxie': (
        'Appears outside Nacrene Museum once you visit the Cave of Being (Route 20 via Surf). '
        'High Defense and Special Defense make it safe to chip with False Swipe before applying sleep or paralysis.'
    ),
    'mesprit': (
        'Appears at the top of Celestial Tower beside the bell after you visit the Cave of Being. '
        'Bring a Dark or Steel lead to take Psychic hits while setting up status.'
    ),
    'azelf': (
        'Appears on Route 23’s northern cliff overlook after the Cave of Being event. '
        'It hits harder than Uxie and Mesprit, so watch for Nasty Plot and apply sleep or paralysis early.'
    ),
    'mewtwo': (
        'Static postgame encounter deep inside Wellspring Cave. '
        'Bring a Dark type immune to Psystrike, watch for Recover, and stock Dusk Balls.'
    ),
    'kyogre': (
        'Static postgame encounter in the Abyssal Ruins beneath Undella Bay. '
        'Drizzle boosts its Water attacks, so pack Water Absorb or a Grass/Dragon wall along with Dive and Net Balls.'
    ),
    'groudon': (
        'Static postgame encounter inside Clay Tunnel. '
        'Drought weakens Water moves; bring a Flying type or Levitate user to avoid Ground hits while throwing Dusk Balls.'
    ),
    'rayquaza': (
        'Follow Zinnia’s sidequest to Johto’s Embedded Tower (Route 47) to find Rayquaza. '
        'Air Lock disables weather effects, so bring a sturdy Steel or Fairy wall and Timer Balls.'
    ),
    'hooh': (
        'Appears atop Ecruteak’s Bell Tower after you defeat all five Kimono Girls in Chapter 13. '
        'Bring a Flash Fire or Rock-resistant lead for Sacred Fire burns and pack Ultra or Timer Balls.'
    ),
    'lugia': (
        'Static encounter in the depths of the Whirl Islands once you have HM07 Waterfall. '
        'Break Multiscale first, watch for Recover, and use Dusk or Dive Balls.'
    ),
    'suicune': (
        'Appears on Route 45 after Eusine’s sightings across Johto. '
        'Bring sleep or paralysis along with Net or Dive Balls, and keep Taunt or Haze if it sets up Calm Mind.'
    ),
    'deoxys': (
        'Static encounter on the Route 47 cliffs as part of Zinnia’s sidequest. '
        'Bring a Dark type to block Psycho Boost, and inspect the meteorite in Nacrene Museum later to change Formes.'
    ),
}

_STORY_RESPAWN_LEGENDS = {'cobalion', 'terrakion', 'virizion'}


def classify_legendary_variant(
    species_name: str,
    level: int,
    kind: str,
    zone: str,
) -> tuple[str, str] | None:
    """Return ``(label, slug)`` differentiator for duplicate Legendary/Gift rows.

    Facts verified against ROM scripts (`a/0/5/6`) and Boundless campaign rules:
    - Swords of Justice (Cobalion Lv 50, Virizion Lv 50, Terrakion Lv 57) appear
      during the Unova story and respawn at Lv 65 after the Hall of Fame if
      defeated or fled.
    - Solgaleo / Lunala each have a Giant Chasm Ultra Wormhole static encounter
      and a P2 Laboratory Lillie storyline gift (whichever Nebby did not evolve into).
    - Eevee has two distinct gift NPCs (Amanita in Castelia City; Bill in Goldenrod).
    """
    norm_sp = _norm_name(species_name)
    zlow = str(zone or '').lower()
    if norm_sp in _STORY_RESPAWN_LEGENDS:
        return ('Postgame Respawn', 'respawn') if int(level) >= 65 else ('First Encounter', 'first')
    if norm_sp in ('solgaleo', 'lunala'):
        if kind == 'gift' or 'p2 lab' in zlow:
            return ('P2 Lab Gift', 'gift')
        return ('Wormhole Static', 'static')
    if norm_sp == 'eevee' and kind == 'gift':
        if 'castelia' in zlow:
            return ('Amanita’s Gift', 'unova')
        if 'goldenrod' in zlow:
            return ('Bill’s Gift', 'johto')
    return None


def parse_special_pin_label(label: str) -> list[dict[str, Any]]:
    """Extract species entries from a map pin label like ``Static: Foo (Lv 66)``."""
    raw = str(label or '').strip()
    if not raw:
        return []
    kind = 'static'
    low = raw.lower()
    if low.startswith('gift:') or low.startswith('starter:'):
        kind = 'gift'
    body = _STATIC_RE.sub(r'\1', raw) if _STATIC_RE.match(raw) else raw
    body = re.sub(r'^Starter:\s*', '', body, flags=re.IGNORECASE).strip()
    body = _TRAILING_FLAVOR_RE.sub('', body).strip()
    parts = [p.strip() for p in re.split(r'\s*/\s*', body) if p.strip()]
    shared_lv = 0
    for part in reversed(parts):
        m = _SPECIES_LV_RE.search(part)
        if m:
            shared_lv = int(m.group('lv'))
            break
    out: list[dict[str, Any]] = []
    for part in parts:
        m = _SPECIES_LV_RE.search(part)
        if m:
            out.append({
                'kind': kind,
                'name': m.group('name').strip(),
                'level': int(m.group('lv')),
                'is_egg': False,
            })
            continue
        em = _EGG_RE.search(part)
        if em:
            out.append({
                'kind': 'egg',
                'name': em.group('name').strip(),
                'level': 1,
                'is_egg': True,
            })
            continue
        cleaned = _TRAILING_FLAVOR_RE.sub('', part).strip()
        if shared_lv > 0:
            out.append({
                'kind': kind,
                'name': cleaned,
                'level': shared_lv,
                'is_egg': False,
            })
            continue
        # Ambush / bare species labels (no Lv) — still treat as static specials.
        if cleaned and _BARE_SPECIES_RE.match(cleaned):
            out.append({
                'kind': kind,
                'name': cleaned,
                'level': 0,
                'is_egg': False,
            })
    return out


def _norm_name(name: str) -> str:
    return re.sub(r'[^a-z0-9]+', '', name.lower())


def _resolve_species(name: str, rom_species_fn: Callable[[str], int]) -> tuple[int, int] | None:
    lookup = name
    fm = 0
    low = lookup.lower()
    if low.startswith('galarian '):
        lookup = lookup.split(' ', 1)[1]
        fm = 1
    elif low.startswith('eternal flower '):
        lookup = lookup.split(' ', 2)[-1]
        fm = 5
    try:
        return int(rom_species_fn(lookup)), fm
    except Exception:
        try:
            return int(rom_species_fn(name)), fm
        except Exception:
            return None


def _placement_zid(mm: dict) -> int:
    """Overworld chapter zid for weaving spreads (parent for interiors)."""
    zid = int(mm['zid'])
    if mm.get('interior') and mm.get('parent_zid') is not None:
        try:
            pz = int(mm['parent_zid'])
            if pz > 0:
                return pz
        except (TypeError, ValueError):
            pass
    return zid


def build_special_spread_plan(
    maps_manifest: list[dict],
    curated_by_ch: dict[str, list[dict]],
    script_events: list[dict],
    rom_species_fn: Callable[[str], int],
    trade_zid_map: dict[int, int],
    compiled_trades: list[dict],
    interior_manifest: Iterable[dict] | None = None,
    curated_name_keys: set[tuple[str, int]] | None = None,
) -> dict[str, Any]:
    """Return auto pages, pin anchors, encounter exclusions, and trade pin injections.

    ``interior_manifest`` maps are scanned for static/gift pins; ``ea`` is written onto
    those interior pins, while pages and wild exclusions are keyed to the parent zone.
    """
    events_by_key: dict[tuple[str, int, str], dict] = {}
    for ev in script_events:
        key = (_norm_name(ev['species']), int(ev.get('form', 0)), str(ev.get('zone', '')))
        if ev.get('hint') or ev.get('shiny'):
            events_by_key[key] = ev

    curated_keys: set[tuple[int, int]] = set()
    curated_anchor_hint: dict[tuple[int, int], str] = {}
    curated_names = set(curated_name_keys or ())
    for ch_id, gifts in curated_by_ch.items():
        for g in gifts:
            rom_species, fm = int(g['rom_species']), int(g.get('form', 0))
            curated_keys.add((rom_species, fm))
            if g.get('choice_group') or 'STARTER CHOICE' in str(g.get('badge', '')).upper():
                curated_anchor_hint[(rom_species, fm)] = 'gift-choice-unova-starter'
            else:
                curated_anchor_hint[(rom_species, fm)] = f'gift-{rom_species}-{fm}'
            # Headline like "Cosmog → Solgaleo / Lunala" / "Deerling → Sawsbuck"
            head = str(g.get('headline', '')).split('→')[0].split('/')[0].strip()
            head = re.sub(r"^(AZ's|Bill's|Amanita's|Benga's|Partner)\s+", '', head, flags=re.IGNORECASE)
            head = head.replace('Eternal Flower ', '').replace('Cap ', '').replace('HA ', '')
            if head:
                curated_names.add((_norm_name(head), fm))

    pages_by_zid: dict[int, list[dict]] = defaultdict(list)
    pin_anchors: dict[str, str] = {}  # "zid:idx" -> anchor
    exclude_by_zid: dict[int, set[tuple[str, int]]] = defaultdict(set)
    used_anchors: set[str] = set()
    pages_by_sp: dict[tuple[int, int], str] = {}

    def alloc_anchor(prefix: str, rom_species: int, fm: int) -> str:
        base = f'{prefix}-{rom_species}-{fm}'
        anc = base
        n = 2
        while anc in used_anchors:
            anc = f'{base}-{n}'
            n += 1
        used_anchors.add(anc)
        return anc

    def add_exclude(zid: int, place_zid: int, name: str, fm: int) -> None:
        key = (_norm_name(name), fm)
        exclude_by_zid[zid].add(key)
        if place_zid != zid:
            exclude_by_zid[place_zid].add(key)

    def is_curated(rom_species: int, fm: int, name: str) -> bool:
        if (rom_species, fm) in curated_keys:
            return True
        return (_norm_name(name), fm) in curated_names

    def curated_anchor(rom_species: int, fm: int, name: str) -> str:
        if (rom_species, fm) in curated_anchor_hint:
            return curated_anchor_hint[(rom_species, fm)]
        # Name-matched curated (e.g. Cosmog ROM id ≠ CHAPTER_GIFT_PAGES rom_species)
        for ch_gifts in curated_by_ch.values():
            for g in ch_gifts:
                head = str(g.get('headline', '')).split('→')[0].split('/')[0].strip()
                head = re.sub(r"^(AZ's|Bill's|Amanita's|Benga's|Partner)\s+", '', head, flags=re.IGNORECASE)
                head = head.replace('Eternal Flower ', '').replace('Cap ', '').replace('HA ', '')
                if _norm_name(head) == _norm_name(name) and int(g.get('form', 0)) == fm:
                    return f'gift-{int(g["rom_species"])}-{fm}'
        return f'gift-{rom_species}-{fm}'

    all_maps: list[dict] = list(maps_manifest) + list(interior_manifest or [])

    for mm in all_maps:
        zid = int(mm['zid'])
        place_zid = _placement_zid(mm)
        ch_id = str(mm.get('ch', ''))
        zone_title = str(mm.get('title', ''))
        parent_title = str(mm.get('parent_title') or '')
        display_zone = parent_title or zone_title
        for idx, pin in enumerate(mm.get('pins', [])):
            k = pin.get('k')
            if k not in ('static', 'gift'):
                continue
            entries = parse_special_pin_label(pin.get('l', ''))
            if not entries:
                continue

            first_ids: list[tuple[int, int]] = []
            resolved_entries: list[dict[str, Any]] = []
            for ent in entries:
                resolved = _resolve_species(ent['name'], rom_species_fn)
                if not resolved:
                    continue
                rom_species, fm = resolved
                first_ids.append((rom_species, fm))
                resolved_entries.append(ent)
                add_exclude(zid, place_zid, ent['name'], fm)
                lookup = ent['name']
                low = lookup.lower()
                if low.startswith('galarian ') or low.startswith('eternal flower '):
                    add_exclude(zid, place_zid, lookup.split(' ', 1)[-1] if low.startswith('galarian ') else lookup.split(' ', 2)[-1], fm)

            if not first_ids:
                continue

            if all(is_curated(rom_species, fm, ent['name']) for (rom_species, fm), ent in zip(first_ids, resolved_entries)):
                if len(first_ids) > 1 and all(
                    curated_anchor_hint.get(sf, '').startswith('gift-choice-')
                    for sf in first_ids
                ):
                    anc = 'gift-choice-unova-starter'
                else:
                    anc = curated_anchor(first_ids[0][0], first_ids[0][1], resolved_entries[0]['name'])
                pin_anchors[f'{zid}:{idx}'] = anc
                pin['ea'] = anc
                continue

            anchor_for_pin = ''
            for ent, (rom_species, fm) in zip(resolved_entries, first_ids):
                if is_curated(rom_species, fm, ent['name']):
                    anc = curated_anchor(rom_species, fm, ent['name'])
                    pages_by_sp.setdefault((rom_species, fm), anc)
                    if not anchor_for_pin:
                        anchor_for_pin = anc
                    continue
                if (rom_species, fm) in pages_by_sp:
                    anc = pages_by_sp[(rom_species, fm)]
                    if not anchor_for_pin:
                        anchor_for_pin = anc
                    continue

                kind = ent['kind']
                prefix = 'static' if kind == 'static' else 'gift'
                anc = alloc_anchor(prefix, rom_species, fm)
                pages_by_sp[(rom_species, fm)] = anc
                if not anchor_for_pin:
                    anchor_for_pin = anc

                event = events_by_key.get((_norm_name(ent['name']), fm, zone_title))
                if not event and parent_title:
                    event = events_by_key.get((_norm_name(ent['name']), fm, parent_title))
                if not event:
                    for (hn, hf, hz), hv in events_by_key.items():
                        if hn == _norm_name(ent['name']) and hf == fm and (
                            hz.lower() in zone_title.lower()
                            or zone_title.lower() in hz.lower()
                            or (parent_title and (hz.lower() in parent_title.lower() or parent_title.lower() in hz.lower()))
                        ):
                            event = hv
                            break
                hint = (event or {}).get('hint', '')
                kind_title = {
                    'static': 'STATIC ENCOUNTER',
                    'gift': 'GIFT POKÉMON',
                    'egg': 'GIFT EGG',
                }[kind]
                emoji = {'static': '⭐', 'gift': '🎁', 'egg': '🥚'}[kind]
                lv = int(ent['level'])
                disp = ent['name']
                norm_disp = _norm_name(disp)
                lore_hook = LEGENDARY_LORE_HOOKS.get(norm_disp, '') if kind == 'static' else ''
                availability = 'One-time encounter' if kind == 'static' else 'One-time gift'
                if lore_hook:
                    when_txt = hint or (
                        'Story encounter (respawns Lv 65 after Hall of Fame)'
                        if norm_disp in _STORY_RESPAWN_LEGENDS
                        else 'Postgame Legendary encounter'
                    )
                    avail_txt = lore_hook
                else:
                    when_txt = hint or availability
                    avail_txt = availability if hint else ''
                page = {
                    'rom_species': rom_species,
                    'form': fm,
                    'evo_rom_species': rom_species,
                    'evo_fm': fm,
                    'level': lv if lv > 0 else 1,
                    'badge': f'{kind_title} · {display_zone.upper()}',
                    'giver': display_zone,
                    'shiny': bool(event and event.get('shiny')),
                    'when': when_txt,
                    'headline': disp,
                    'availability': avail_txt,
                    'nature': 'Any Nature (0–31 IVs)' if kind == 'static' else 'Any Nature (gift IVs unless noted)',
                    'key_tms': [],
                    'kind': kind,
                    'auto': True,
                    'anchor': anc,
                    'after_stage': None,
                    'order': 65 if kind == 'static' else 70,
                    'chid': ch_id,
                    'emoji': emoji,
                    'source_zid': zid,
                    'place_zid': place_zid,
                }
                pages_by_zid[place_zid].append(page)

            if anchor_for_pin:
                pin_anchors[f'{zid}:{idx}'] = anchor_for_pin
                pin['ea'] = anchor_for_pin

    # Inject overworld trade pins + full-page spreads
    trade_pages_by_zid: dict[int, list[dict]] = defaultdict(list)
    trades_by_idx = {int(t['index']): t for t in compiled_trades}
    zid_to_mm = {int(m['zid']): m for m in maps_manifest}
    for tidx, zid in trade_zid_map.items():
        tr = trades_by_idx.get(int(tidx))
        mm = zid_to_mm.get(int(zid))
        if not tr or not mm:
            continue
        anc = f'gift-trade-{tidx}'
        used_anchors.add(anc)
        # Place near an existing interior pin when possible, else upper-center.
        ix, iy = 50.0, 18.0
        for p in mm.get('pins', []):
            if p.get('k') == 'interior':
                ix = float(p.get('x', ix))
                iy = max(8.0, float(p.get('y', iy)) - 6.0)
                break
        code_n = 1 + sum(1 for p in mm.get('pins', []) if p.get('k') == 'trade')
        pin = {
            'k': 'trade',
            'c': f'🤝{code_n}',
            'x': round(ix, 2),
            'y': round(iy, 2),
            'ax': round(ix, 2),
            'ay': round(iy, 2),
            'ld': 0,
            'l': f'Trade: {tr["disp"]} (for {tr["want"]})',
            's': tr.get('note') or tr.get('location', ''),
            'ea': anc,
            'trade_idx': int(tidx),
        }
        idx = len(mm.setdefault('pins', []))
        mm['pins'].append(pin)
        pin_anchors[f'{zid}:{idx}'] = anc
        exclude_by_zid[zid].add((_norm_name(tr['species']), int(tr.get('form', 0))))
        trade_pages_by_zid[zid].append({
            'trade': tr,
            'anchor': anc,
            'kind': 'trade',
            'order': 75,
        })

    return {
        'pages_by_zid': dict(pages_by_zid),
        'trade_pages_by_zid': dict(trade_pages_by_zid),
        'pin_anchors': pin_anchors,
        'exclude_by_zid': {z: set(v) for z, v in exclude_by_zid.items()},
        'used_anchors': used_anchors,
    }
