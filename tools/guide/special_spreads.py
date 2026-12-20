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
        'The iron-willed leader of Unova’s Swords of Justice steps right onto Route 13 to measure your mettle. '
        'Pack False Swipe and Dusk or Timer Balls; if it faints, it returns at Lv 65 after the Hall of Fame.'
    ),
    'terrakion': (
        'Terrakion blocks the mountain path on Route 22 with the force of a collapsing cliffside, testing whether '
        'your team can match its charge. Bring status and bulky Fighting resists—knocking it out sends it back here '
        'at Lv 65 after the League.'
    ),
    'virizion': (
        'Swift and guarded, Virizion watches Route 11’s forest stream for Trainers worthy of the Swords of Justice. '
        'Watch its Giga Drain recovery while chipping its HP, and remember it returns at Lv 65 postgame if it falls.'
    ),
    'kyurem': (
        'After you reclaim N’s dragon atop Dragonspiral Tower, the empty husk of Unova’s Original Dragon waits '
        'quietly in Giant Chasm’s inner cavern. Catch it to claim the DNA Splicers left nearby and unlock Absofusion.'
    ),
    'reshiram': (
        'Bring the Light Stone from N’s ruined castle to the spire of Dragonspiral Tower to wake the Dragon of Truth. '
        'Stock Ultra Balls and a Flash Fire or Dragon-resistant lead so its scorching STAB moves don’t cut the capture short.'
    ),
    'zekrom': (
        'Carry the Dark Stone from N’s ruined castle to the top of Dragonspiral Tower to awaken the Dragon of Ideals. '
        'A Ground type blanks its Electric attacks while you whittle it down for Dusk or Timer Balls.'
    ),
    'latias': (
        'Playful and elusive, the Eon Pokémon drifts through the overgrown ruins of the Dreamyard after you clear '
        'the League. Bring a status user and watch for Recover or Psychic chip while you wear its HP down.'
    ),
    'latios': (
        'Swooping through the Dreamyard’s crumbling arches once the Hall of Fame is behind you, Latios hits hard from '
        'the special side. A sturdy Steel or Dark type lets you stall safely into Timer Ball range.'
    ),
    'cresselia': (
        'Carry the Lunar Wing from Lentimas’s Strange House onto Marvelous Bridge to call down the Lunar Pokémon. '
        'High bulk and Moonlight make it a patient catch—use Taunt or status before burning through your Poké Balls.'
    ),
    'uxie': (
        'Once released from the Cave of Being, the Being of Knowledge materializes outside Nacrene Museum. '
        'Its massive defenses let it survive almost any stray hit, making False Swipe and sleep or paralysis the cleanest capture line.'
    ),
    'mesprit': (
        'Freed from the Cave of Being, the Being of Emotion waits at the top of Celestial Tower beside the memorial '
        'bell. Bring Dark or Steel coverage to absorb Psychic attacks while you set up status.'
    ),
    'azelf': (
        'After the Cave of Being event, the Being of Will perches high on Route 23’s canyon overlook. '
        'It hits much harder than its siblings—watch for Nasty Plot and lock it down with sleep or paralysis early.'
    ),
    'mewtwo': (
        'Hidden deep inside Wellspring Cave, Kanto’s engineered Psychic apex waits in near-total silence. '
        'Respect its blistering Speed and Recover—bring a Dark type immune to Psystrike and plenty of Dusk Balls.'
    ),
    'kyogre': (
        'Beneath Undella Bay’s sunken Abyssal Ruins sleeps Hoenn’s primordial ruler of the seas. '
        'Drizzle turns every Water move into a threat, so pack Water Absorb or a sturdy Grass/Dragon wall alongside Dive and Net Balls.'
    ),
    'groudon': (
        'Deep inside Clay Tunnel’s subterranean rock, Hoenn’s continent-shaper radiates relentless Drought sunlight. '
        'Ground immunities like Flying types or Levitate users buy you safe turns to chip it down for Dusk Balls.'
    ),
    'rayquaza': (
        'Following Zinnia’s trail to Johto’s Embedded Tower brings you face to face with the sky dragon that quells '
        'Hoenn’s storms. Air Lock shuts down weather tricks, so rely on sturdy Steel or Fairy walls and Timer Balls.'
    ),
    'hooh': (
        'Summoned by the Kimono Girls’ dance atop Ecruteak’s Bell Tower, the Rainbow Pokémon descends in a blaze of '
        'Sacred Fire. Bring Rock-resistant bulk or Flash Fire, watch for burn chip, and stock Ultra or Timer Balls.'
    ),
    'lugia': (
        'Deep beneath the roaring currents of the Whirl Islands rests the guardian of the seas. '
        'Multiscale softens your opening hit and Recover stretches the fight out—chip it first, then settle in with Dusk or Dive Balls.'
    ),
    'suicune': (
        'After leading Eusine across Johto’s lakes and shores, the North Wind finally stops on Route 45 to test you '
        'directly. Its calm bulk pairs well with sleep or paralysis and Net or Dive Balls.'
    ),
    'deoxys': (
        'Drawn down to the sea cliffs of Route 47 at the end of Zinnia’s trail, the DNA Pokémon strikes with alien '
        'speed and power. Bring a Dark type to block Psycho Boost, and visit Nacrene Museum’s meteorite later to swap Formes.'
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


def _resolve_species(name: str, species_id_fn: Callable[[str], int]) -> tuple[int, int] | None:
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
        return int(species_id_fn(lookup)), fm
    except Exception:
        try:
            return int(species_id_fn(name)), fm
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
    species_id_fn: Callable[[str], int],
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
            sid, fm = int(g['species_id']), int(g.get('form', 0))
            curated_keys.add((sid, fm))
            if g.get('choice_group') or 'STARTER CHOICE' in str(g.get('badge', '')).upper():
                curated_anchor_hint[(sid, fm)] = 'gift-choice-unova-starter'
            else:
                curated_anchor_hint[(sid, fm)] = f'gift-{sid}-{fm}'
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

    def alloc_anchor(prefix: str, sid: int, fm: int) -> str:
        base = f'{prefix}-{sid}-{fm}'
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

    def is_curated(sid: int, fm: int, name: str) -> bool:
        if (sid, fm) in curated_keys:
            return True
        return (_norm_name(name), fm) in curated_names

    def curated_anchor(sid: int, fm: int, name: str) -> str:
        if (sid, fm) in curated_anchor_hint:
            return curated_anchor_hint[(sid, fm)]
        # Name-matched curated (e.g. Cosmog ROM id ≠ CHAPTER_GIFT_PAGES species_id)
        for ch_gifts in curated_by_ch.values():
            for g in ch_gifts:
                head = str(g.get('headline', '')).split('→')[0].split('/')[0].strip()
                head = re.sub(r"^(AZ's|Bill's|Amanita's|Benga's|Partner)\s+", '', head, flags=re.IGNORECASE)
                head = head.replace('Eternal Flower ', '').replace('Cap ', '').replace('HA ', '')
                if _norm_name(head) == _norm_name(name) and int(g.get('form', 0)) == fm:
                    return f'gift-{int(g["species_id"])}-{fm}'
        return f'gift-{sid}-{fm}'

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
                resolved = _resolve_species(ent['name'], species_id_fn)
                if not resolved:
                    continue
                sid, fm = resolved
                first_ids.append((sid, fm))
                resolved_entries.append(ent)
                add_exclude(zid, place_zid, ent['name'], fm)
                lookup = ent['name']
                low = lookup.lower()
                if low.startswith('galarian ') or low.startswith('eternal flower '):
                    add_exclude(zid, place_zid, lookup.split(' ', 1)[-1] if low.startswith('galarian ') else lookup.split(' ', 2)[-1], fm)

            if not first_ids:
                continue

            if all(is_curated(sid, fm, ent['name']) for (sid, fm), ent in zip(first_ids, resolved_entries)):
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
            for ent, (sid, fm) in zip(resolved_entries, first_ids):
                if is_curated(sid, fm, ent['name']):
                    anc = curated_anchor(sid, fm, ent['name'])
                    pages_by_sp.setdefault((sid, fm), anc)
                    if not anchor_for_pin:
                        anchor_for_pin = anc
                    continue
                if (sid, fm) in pages_by_sp:
                    anc = pages_by_sp[(sid, fm)]
                    if not anchor_for_pin:
                        anchor_for_pin = anc
                    continue

                kind = ent['kind']
                prefix = 'static' if kind == 'static' else 'gift'
                anc = alloc_anchor(prefix, sid, fm)
                pages_by_sp[(sid, fm)] = anc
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
                    'species_id': sid,
                    'form': fm,
                    'evo_sid': sid,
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
        anc = f'trade-{tidx}'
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
