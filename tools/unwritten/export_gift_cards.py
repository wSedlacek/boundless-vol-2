"""Act I input adapter for the strategy guide's gift, static, choice and trade renderers."""
import json
from pathlib import Path
from urllib.parse import quote

import ndspy.narc
import ndspy.rom

from tools.workspace import find_vanilla_black1

ROOT = Path(__file__).resolve().parents[2]


def static_cards(lut, render_gift):
    """Legendary and static encounters that Act I opens, on the same page as every other chapter's."""
    world = json.loads((ROOT / 'web/src/lib/unwritten-trainers.json').read_text())
    maps = {pin['th']: pin['map'] for area in (*world['areaPins'].values(), *world['landmarks'].values())
            for pin in area['pins'] if pin['k'] == 'static'}
    cards = {}
    for st in json.loads((ROOT / 'data/unwritten/statics.json').read_text())['linked_statics']:
        if st['requires_bw1_clear'] or st['stage'] == 'suppressed_unwritten':
            continue
        name = st['species']
        rom_species = lut.rom_species(name)
        location = st['bw1_location'].replace(' - BW1 Exclusive', '')
        anchor = 'unwritten-static-' + quote(name, safe="!~*'()")
        cards[anchor] = render_gift({
            'kind': 'static', 'auto': True, 'anchor': anchor, 'chapter_zone': maps[anchor], 'story': st['note'],
            'rom_species': rom_species, 'form': 0, 'evo_rom_species': rom_species, 'level': st['bw1_level'],
            'giver': location, 'headline': name, 'badge': f'STATIC ENCOUNTER · {location.upper()}',
            'when': f"unwritten.bw1StoryBadgeTag {st['min_badges']}+)", 'availability': st['note'],
            'nature': 'Any Nature (0–31 IVs)', 'track': f'mon:{rom_species}',
        })
    return cards


def export_cards(lut, decode_trade, render_trade, render_gift, render_choice, starters):
    source = find_vanilla_black1()
    if not source:
        raise FileNotFoundError('The Pokémon Black ROM is required to read Act I trades')
    records = ndspy.narc.NARC(ndspy.rom.NintendoDSRom.fromFile(str(source)).getFileByName('a/1/6/5')).files
    chapters = json.loads((ROOT / 'data/unwritten/bw1_gifts.json').read_text())
    cards = {}
    for gifts in chapters.values():
        for gift in gifts:
            anchor = gift['id']
            if anchor == 'v3-gf-starter':
                if [lut.species_names[g['rom_species']] for g in starters] != gift['species']:
                    raise ValueError('The two Unova starter pools disagree')
                options = [
                    dict(g, chapter_zone=gift['zone'], giver=gift['location'], level=gift['level'],
                         matchups='unwritten.starter.' + species.lower())
                    for g, species in zip(starters, gift['species'])
                ]
                cards[anchor] = render_choice(anchor, options, starter_location=gift['location'],
                                              hint=gift['detail'], anchor=anchor)
                continue
            if gift['kind'] == 'trade':
                index = gift['tradeIndex']
                trade = decode_trade(records[index], index, {
                    'category': 'bw1', 'location': gift['location'],
                    'milestone': gift['milestone'], 'note': gift['detail'],
                })
                if (trade['want'], trade['species'], trade['level']) != (
                    gift['giveSpecies'], gift['species'][0], gift['level']
                ):
                    raise ValueError(f'BW1 trade {index} disagrees with {anchor}')
                trade['chapter_zone'] = gift['zone']
                trade['track'] = 'ev:' + anchor
                cards[anchor] = render_trade({'trade': trade, 'anchor': anchor})
                continue
            parts = []
            for name in gift['species']:
                build = gift['builds'][name]
                parts.append({
                    'chapter_zone': gift['zone'],
                    'track': 'ev:' + anchor if len(gift['species']) == 1 else None,
                    'anchor': anchor, 'rom_species': lut.rom_species(name), 'form': 0,
                    'evo_rom_species': build['evolution'], 'level': gift['level'], 'giver': gift['location'],
                    'headline': gift['title'], 'badge': 'Gift Pokémon · ' + gift['location'],
                    'when': gift['when'], 'summary': gift['detail'], 'nature': build['nature'],
                    'ability_tip': build['ability_tip'], 'matchups': build['matchups'],
                })
            if len(parts) > 1:
                cards[anchor] = render_choice(anchor, parts, title=gift['title'], hint=gift['detail'], anchor=anchor)
            else:
                cards[anchor] = render_gift(parts[0])
    cards.update(static_cards(lut, render_gift))
    from tools.unwritten.aspertia import PARTNERS
    options = []
    for name, rom_species, final, nature, strategy, synergy, matchup in PARTNERS:
        if lut.rom_species(name) != rom_species:
            raise ValueError(f'Unexpected starter ID for {name}')
        options.append(dict(chapter_zone=427, rom_species=rom_species, level=5, form=0,
                            evo_rom_species=lut.rom_species(final), giver='Bianca · Aspertia Lookout',
                            headline=name, badge='Starter', when='Aspertia Lookout', summary=strategy,
                            nature=nature, ability_tip=synergy, matchups=matchup))
    cards['v3-aspertia'] = render_choice('v3-aspertia', options, starter_location='Aspertia Lookout',
        title='Choose Your Partner at Aspertia Lookout', anchor='gift-choice-unova-starter',
        hint='Bianca brings three partners from Johto, Hoenn and Kalos, along with your own brand-new Pokédex from Professor Juniper’s lab.')
    target = ROOT / 'web/src/lib/unwritten-gifts.json'
    target.write_text(json.dumps(cards, ensure_ascii=False, indent=2) + '\n')
    print(f'Wrote {len(cards)} cards to {target}')
