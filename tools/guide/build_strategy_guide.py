#!/usr/bin/env python3
"""Generate an old-school printed-magazine-style HTML Strategy Guide for all 29
milestone battles in Boundless Black 2 Redux (Unova Splits 0-8 + Johto Acts I-III).

Pulls 100% live rosters, Redux typings, Redux move BP/types/categories, Gym Guide
briefings, Mega Stone rewards, and verified Tier 1-2 counterplay strategies directly
from build/bb2_enhanced_redux.nds and data/redux/*.json (STRICTLY READ-ONLY on repo).
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import ndspy.narc
import ndspy.rom

from research.ingest_nds_roms import TYPES
from tools.redux_lib import (
    BASE_ENHANCED_ROM,
    BB2Lookup,
    get_personal_entry_idx,
    norm_key,
    read_move,
    read_personal,
)

GUIDE_DIR = Path(__file__).resolve().parent
REPO = GUIDE_DIR.parent.parent
OUT_HTML = REPO / 'build' / 'redux_strategy_guide.html'

TYPE_COLORS = {
    'Normal':   '#9fa19f', 'Fire':     '#e62829', 'Water':    '#2980ef',
    'Electric': '#fac000', 'Grass':    '#3fa129', 'Ice':      '#3dcef3',
    'Fighting': '#ff8000', 'Poison':   '#9141cb', 'Ground':   '#915121',
    'Flying':   '#81b9ef', 'Psychic':  '#ef4179', 'Bug':      '#91a119',
    'Rock':     '#afa981', 'Ghost':    '#704170', 'Dragon':   '#5060e1',
    'Dark':     '#624d4e', 'Steel':    '#60a1b8', 'Fairy':    '#ef70ef',
}

CAT_LABELS = {0: ('STAT', '#64748b'), 1: ('PHYS', '#dc2626'), 2: ('SPEC', '#2563eb')}

# Showdown trainer portrait slugs
TRAINER_SPRITES = {
    'cheren':   'cheren-gen5bw2',
    'roxie':    'roxie',
    'burgh':    'burgh',
    'elesa':    'elesa-gen5bw2',
    'clay':     'clay',
    'skyla':    'skyla',
    'drayden':  'drayden',
    'marlon':   'marlon',
    'colress':  'colress',
    'ghetsis':  'ghetsis-gen5bw2',
    'shauntal': 'shauntal',
    'grimsley': 'grimsley',
    'marshal':  'marshal',
    'caitlin':  'caitlin',
    'iris':     'iris-gen5bw2',
    'chuck':    'chuck',
    'jasmine':  'jasmine',
    'morty':    'morty',
    'falkner':  'falkner',
    'bugsy':    'bugsy',
    'whitney':  'whitney',
    'pryce':    'pryce',
    'clair':    'clair',
    'will':     'will',
    'koga':     'koga',
    'bruno':    'bruno',
    'karen':    'karen',
    'lance':    'lance',
    'red':      'red',
}

# Mega stone -> Showdown suffix override (standard ones default to -mega)
MEGA_STONE_SPECIES = {
    'charizarditex': ('charizard', 'megax'),
    'charizarditey': ('charizard', 'megay'),
    'mewtwonitex':   ('mewtwo', 'megax'),
    'mewtwonitey':   ('mewtwo', 'megay'),
    'scizorite':     ('scizor', 'mega'),
    'beedrillite':   ('beedrill', 'mega'),
    'altarianite':   ('altaria', 'mega'),
    'metagrossite':  ('metagross', 'mega'),
    'gengarite':     ('gengar', 'mega'),
    'steelixite':    ('steelix', 'mega'),
    'abomasite':     ('abomasnow', 'mega'),
    'tyranitarite':  ('tyranitar', 'mega'),
    'salamencite':   ('salamence', 'mega'),
    'lucarionite':   ('lucario', 'mega'),
    'garchompite':   ('garchomp', 'mega'),
    'gyaradosite':   ('gyarados', 'mega'),
    'houndoominite': ('houndoom', 'mega'),
    'heracronite':   ('heracross', 'mega'),
    'kangaskhanite': ('kangaskhan', 'mega'),
    'lopunnite':     ('lopunny', 'mega'),
    'galladite':     ('gallade', 'mega'),
    'pidgeotite':    ('pidgeot', 'mega'),
    'ampharosite':   ('ampharos', 'mega'),
    'gardevoirite':  ('gardevoir', 'mega'),
    'alakazite':     ('alakazam', 'mega'),
    'absolite':      ('absol', 'mega'),
    'aerodactylite': ('aerodactyl', 'mega'),
    'blazikenite':   ('blaziken', 'mega'),
    'swampertite':   ('swampert', 'mega'),
    'sceptilite':    ('sceptile', 'mega'),
    'venusaurite':   ('venusaur', 'mega'),
    'blastoisinite': ('blastoise', 'mega'),
    'banettite':     ('banette', 'mega'),
    'mawilite':      ('mawile', 'mega'),
    'medichamite':   ('medicham', 'mega'),
    'sableyenite':   ('sableye', 'mega'),
    'sharpedonite':  ('sharpedo', 'mega'),
    'slowbronite':   ('slowbro', 'mega'),
    'pinsirite':     ('pinsir', 'mega'),
    'aggronite':     ('aggron', 'mega'),
    'manectite':     ('manectric', 'mega'),
    'glalitite':     ('glalie', 'mega'),
    'latiasite':     ('latias', 'mega'),
    'latiosite':     ('latios', 'mega'),
    'diancite':      ('diancie', 'mega'),
    'audinite':      ('audino', 'mega'),
    'cameruptite':   ('camerupt', 'mega'),
}

# BB2 custom/Z-A megas without Showdown home mega art gracefully fall back to base species art
REGIONAL_FORM_SLUGS = {
    ('rattata', 1): 'rattata-alola', ('raticate', 1): 'raticate-alola',
    ('vulpix', 1): 'vulpix-alola', ('ninetales', 1): 'ninetales-alola',
    ('sandshrew', 1): 'sandshrew-alola', ('sandslash', 1): 'sandslash-alola',
    ('raichu', 1): 'raichu-alola', ('diglett', 1): 'diglett-alola', ('dugtrio', 1): 'dugtrio-alola',
    ('meowth', 1): 'meowth-alola', ('meowth', 2): 'meowth-galar',
    ('persian', 1): 'persian-alola', ('geodude', 1): 'geodude-alola',
    ('graveler', 1): 'graveler-alola', ('golem', 1): 'golem-alola',
    ('grimer', 1): 'grimer-alola', ('muk', 1): 'muk-alola',
    ('exeggutor', 1): 'exeggutor-alola', ('marowak', 1): 'marowak-alola',
    ('growlithe', 1): 'growlithe-hisui', ('arcanine', 1): 'arcanine-hisui',
    ('voltorb', 1): 'voltorb-hisui', ('electrode', 1): 'electrode-hisui',
    ('typhlosion', 1): 'typhlosion-hisui', ('qwilfish', 1): 'qwilfish-hisui',
    ('sneasel', 1): 'sneasel-hisui', ('samurott', 1): 'samurott-hisui',
    ('lilligant', 1): 'lilligant-hisui', ('zorua', 1): 'zorua-hisui',
    ('zoroark', 1): 'zoroark-hisui', ('braviary', 1): 'braviary-hisui',
    ('sliggoo', 1): 'sliggoo-hisui', ('goodra', 1): 'goodra-hisui',
    ('avalugg', 1): 'avalugg-hisui', ('decidueye', 1): 'decidueye-hisui',
    ('ponyta', 1): 'ponyta-galar', ('rapidash', 1): 'rapidash-galar',
    ('slowpoke', 1): 'slowpoke-galar', ('slowbro', 1): 'slowbro-galar',
    ('slowking', 1): 'slowking-galar', ('farfetchd', 1): 'farfetchd-galar',
    ('weezing', 1): 'weezing-galar', ('mrmime', 1): 'mrmime-galar',
    ('corsola', 1): 'corsola-galar', ('zigzagoon', 1): 'zigzagoon-galar',
    ('linoone', 1): 'linoone-galar', ('darumaka', 1): 'darumaka-galar',
    ('darmanitan', 2): 'darmanitan-galar', ('yamask', 1): 'yamask-galar',
    ('stunfisk', 1): 'stunfisk-galar', ('wooper', 1): 'wooper-paldea',
    ('tauros', 1): 'tauros-paldeacombat', ('tauros', 2): 'tauros-paldeablaze', ('tauros', 3): 'tauros-paldeaaqua',
    ('rotom', 1): 'rotom-heat', ('rotom', 2): 'rotom-wash', ('rotom', 3): 'rotom-frost',
    ('rotom', 4): 'rotom-fan', ('rotom', 5): 'rotom-mow',
    ('lycanroc', 1): 'lycanroc-midnight', ('lycanroc', 2): 'lycanroc-dusk',
    ('oricorio', 1): 'oricorio-pompom', ('oricorio', 2): 'oricorio-pau', ('oricorio', 3): 'oricorio-sensu',
    ('toxtricity', 1): 'toxtricity-lowkey', ('indeedee', 1): 'indeedee-f',
    ('meowstic', 1): 'meowstic-f', ('basculegion', 1): 'basculegion-f',
    ('urshifu', 1): 'urshifu-rapidstrike', ('oinkologne', 1): 'oinkologne-f',
    ('palafin', 1): 'palafin-hero', ('gimmighoul', 1): 'gimmighoul-roaming',
}


def format_mon_name(species: str, form: int = 0) -> str:
    """Format a species + form index into a clean human-readable name (never 'F1')."""
    if not form:
        return species
    base = norm_key(species)
    slug = REGIONAL_FORM_SLUGS.get((base, form), '')
    if '-alola' in slug:
        return f'Alolan {species}'
    if '-galar' in slug:
        return f'Galarian {species}'
    if '-hisui' in slug:
        return f'Hisuian {species}'
    if slug.endswith('-paldeacombat'):
        return f'Paldean {species} (Combat)'
    if slug.endswith('-paldeablaze'):
        return f'Paldean {species} (Blaze)'
    if slug.endswith('-paldeaaqua'):
        return f'Paldean {species} (Aqua)'
    if '-paldea' in slug:
        return f'Paldean {species}'
    if slug and '-' in slug:
        suf = slug.split('-', 1)[1]
        special = {
            'f': 'Female', 'lowkey': 'Low Key', 'rapidstrike': 'Rapid Strike',
            'pompom': 'Pom-Pom', 'pau': "Pa'u",
        }
        return f'{species} ({special.get(suf, suf.title())})'
    return species


def showdown_slug(species: str, form: int = 0, held_item: str = '') -> tuple[str, str, bool]:
    """Return (primary_slug, fallback_base_slug, is_mega)."""
    base = norm_key(species)
    # Fix Gen-5 10-char truncations if any slipped in
    fix_map = {
        'corvknight': 'corviknight', 'barrskewda': 'barraskewda', 'kilwattrel': 'kilowattrel',
        'fletchindr': 'fletchinder', 'crabmnable': 'crabominable', 'centskorch': 'centiskorch',
        'stonjorner': 'stonjourner', 'poltegeist': 'polteageist', 'dudnsparce': 'dudunsparce',
        'basculgion': 'basculegion', 'bramblghst': 'brambleghast', 'meowscrada': 'meowscarada',
        'squawkbily': 'squawkabilly', 'nidoranf': 'nidoranf', 'nidoranm': 'nidoranm',
        'hooh': 'hooh', 'porygonz': 'porygonz', 'kommoo': 'kommoo', 'jangmoo': 'jangmoo', 'hakamoo': 'hakamoo',
        'mrime': 'mrrime', 'mrrime': 'mrrime', 'mrmime': 'mrmime', 'mimejr': 'mimejr',
        'tapukoko': 'tapukoko', 'tapulele': 'tapulele', 'tapubulu': 'tapubulu', 'tapufini': 'tapufini',
        'greattusk': 'greattusk', 'ironhands': 'ironhands', 'ironvaliant': 'ironvaliant',
        'ironmoth': 'ironmoth', 'ironbundle': 'ironbundle', 'fluttermane': 'fluttermane',
        'roaringmoon': 'roaringmoon', 'roarngmoon': 'roaringmoon', 'walkingwake': 'walkingwake',
        'ragingbolt': 'ragingbolt', 'gougingfire': 'gougingfire', 'kingambit': 'kingambit',
        'chiyu': 'chiyu', 'chienpao': 'chienpao', 'tinglu': 'tinglu', 'wochien': 'wochien',
        'baxcalibur': 'baxcalibur', 'gholdengo': 'gholdengo', 'annihilape': 'annihilape',
    }
    base = fix_map.get(base, base)
    if form and (base, form) in REGIONAL_FORM_SLUGS:
        base_f = REGIONAL_FORM_SLUGS[(base, form)]
    else:
        base_f = base
    it_k = norm_key(held_item or '')
    is_mega = False
    if it_k in MEGA_STONE_SPECIES:
        ms_sp, suf = MEGA_STONE_SPECIES[it_k]
        if ms_sp == base:
            return f'{base}-{suf}', base_f, True
    if it_k.endswith('ite') and it_k not in ('eviolite', 'weaknesspolicy', 'whiteherb'):
        # Custom Z-A / BB2 Mega Stone (Eelektrossite, Excadrite, Drampanite, Starminite, Malamarite, Chandelurite, Dragalgite, Scraftinite)
        # Try -mega on Showdown, gracefully falling back to base_f if Showdown doesn't host Z-A mega art yet!
        return f'{base}-mega', base_f, True
    return base_f, base, False


def sprite_img(species: str, form: int = 0, held_item: str = '', size: int = 76, cls: str = 'poke-art') -> str:
    prim, fb, _ = showdown_slug(species, form, held_item)
    u1 = f'https://play.pokemonshowdown.com/sprites/home/{prim}.png'
    u2 = f'https://play.pokemonshowdown.com/sprites/home/{fb}.png'
    u3 = f'https://play.pokemonshowdown.com/sprites/dex/{fb}.png'
    alt = html.escape(species)
    return (
        f'<img class="{cls}" src="{u1}" alt="{alt}" width="{size}" height="{size}" loading="lazy" '
        f'onerror="if(!this.dataset.f1){{this.dataset.f1=1;this.src=\'{u2}\';}}'
        f'else if(!this.dataset.f2){{this.dataset.f2=1;this.src=\'{u3}\';}}'
        f'else{{this.style.display=\'none\';}}" />'
    )


def trainer_img(key: str, label: str) -> str:
    slug = TRAINER_SPRITES[key]
    u1 = f'https://play.pokemonshowdown.com/sprites/trainers/{slug}.png'
    alt = html.escape(label)
    return f'<img class="leader-portrait" src="{u1}" alt="{alt}" width="92" height="92" loading="lazy" />'


# Rich tactical blueprints & multiple distinct winning strategies per chapter
# (Unova uses verified curriculum.json solutions + adds named strategic archetypes;
#  Johto adds full verified counterplay cards + 3 distinct tactical approaches per boss!)
CHAPTER_META = [
    # ==================== PART I: UNOVA GYM CIRCUIT ====================
    dict(
        part='I', part_title='Part I — The Unova Gym Circuit',
        key='cheren', title='Chapter 1: Aspertia City Gym — Cheren',
        badge='Basic Badge', theme='#64748b', split='Aspertia City', cap=13,
        location='Aspertia City Gym', reward='Basic Badge · TM83 Work Up · Lv 18 Cap Unlock',
        normal_tid=156, challenge_tid=764, curr_match='Cheren', hint_bank=171,
        gimmick='Patrat opens with Work Up pressure. Challenge Lillipup can punish a knockout with Retaliate.',
        prep='Visit the Aspertia PokéMart for TM83 Work Up, TM17 Protect, Oran Berries, and Pecha Berries (Poké Balls are ₽100 and Repels ₽10). Train your team close to Lv 13 in Floccesy Ranch.',
        strategies=[
            (
                'Fighting-Type Rush',
                'Riolu or Machop from Floccesy Ranch with an Oran Berry.',
                'Lead your Fighting-type and hit Patrat immediately with Force Palm or Low Kick before it can stack Work Up. Against Lillipup, use Counter or super-effective Fighting STAB to drop it before its Attack snowballs.',
            ),
            (
                'Taunt and Stamina',
                'Route 20 Rookidee with Stamina, Taunt and Peck.',
                'Taunt stops Work Up. Rookidee resists Mach Punch. Against Challenge Aipom, Stamina raises Defense after Fake Out, but the hit still flinches and Quick Attack deals neutral damage.',
            ),
            (
                'Paralysis and Attack control',
                'Floccesy Ranch Mareep with Thunder Wave and Growl.',
                'Use Growl against physical attackers. Thunder Wave helps slower teammates move first against ordinary attacks. It does not remove priority.',
            ),
        ],
    ),
    dict(
        part='I', key='roxie', title='Chapter 2: Virbank City Gym — Roxie',
        badge='Toxic Badge', theme='#9141cb', split='Virbank City', cap=18,
        location='Virbank City Gym', reward='Toxic Badge · TM09 Venoshock · Lv 24 Cap Unlock',
        normal_tid=157, challenge_tid=765, curr_match='Roxie', hint_bank=181,
        gimmick='Toxic Spikes + Venoshock doubles + Speed Boost Whirlipede (Challenge adds Poison/Fire Koffing & Venoshock pressure).',
        prep='Stop by the Virbank PokéMart for TM12 Taunt, TM39 Rock Tomb, Sitrus Berries, ₽1,000 Heart Scales, and grab the Metal Coat hidden inside Virbank Complex.',
        strategies=[
            (
                'Two independent catches',
                'Magnemite from Virbank Complex or Psyduck from Floccesy Ranch.',
                'Magnemite ignores Toxic Spikes. Switch out against Salandit because Corrosion lets Toxic poison Steel types. A Lv 16 Psyduck can hit Salandit and Glimmet with Water Pulse without triggering Toxic Debris.',
            ),
            (
                'Absorb Toxic Spikes with a Poison-Type',
                'Neutralizing Gas Koffing from Virbank Complex with Clear Smog.',
                'Switch Koffing in to absorb Toxic Spikes. Levitate Koffing cannot clear them. Removing spikes does not cure poison. Use a Pecha Berry to keep Venoshock from dealing double damage.',
            ),
            (
                'Deny Hazards & Slow Down Whirlipede',
                'TM12 Taunt and TM39 Rock Tomb (Virbank PokéMart) on a fast lead, plus Guts Timburr (Virbank Complex).',
                'Open with TM12 Taunt on Turn 1 to stop Toxic Spikes from ever going up. When Speed Boost Whirlipede enters, use TM39 Rock Tomb to keep its Speed down—or let Guts Timburr absorb Poison for a +50% Attack boost and sweep with Rock Throw and Low Kick.',
            ),
        ],
    ),
    dict(
        part='I', key='burgh', title='Chapter 3: Castelia City Gym — Burgh',
        badge='Insect Badge', theme='#65a30d', split='Castelia City', cap=24,
        location='Castelia City Gym', reward='Insect Badge · Scizorite (Mega Debut!) · Lv 30 Cap Unlock',
        normal_tid=154, challenge_tid=766, curr_match='Burgh', hint_bank=35,
        gimmick='Mega Evolution Debut! Sticky Web speed control + Struggle Bug SpA drops + Mega Scizor & Sharpness ace Leavanny.',
        prep='Pick up the Fire Stone in Castelia Sewers if you want an early Arcanine, Ninetales, or Simisear—and stock Sitrus Berries or Cheri Berries at Castelia’s PokéMart.',
        strategies=[
            (
                'Web-Immune Fire/Flying Sweep',
                'Fletchinder (catch Fletchling on Route 19), Charmeleon, or Golbat (Castelia Sewers).',
                'Lead your Flying-type to completely ignore Sticky Web and take 1/4 damage from Bug and Grass attacks. Click Flame Charge on Fletchinder to raise your Speed ahead of Mega Scizor and Leavanny, then roast Burgh’s entire lineup.',
            ),
            (
                'Intimidate + Fire Wallbreaker',
                'Intimidate Growlithe or Arcanine (Virbank Complex + Castelia Sewers Fire Stone) + a Water or Ground teammate.',
                'Switch Growlithe in on Mega Scizor or Leavanny to cut their Attack with Intimidate and threaten instant 4× Fire Fang / Flame Wheel KOs. Keep your Water or Ground partner ready strictly for Dwebble’s Rock coverage.',
            ),
            (
                'Fast Taunt + Sturdy Rock Wall',
                'Golbat with TM12 Taunt (Castelia Sewers) paired with Sturdy Roggenrola/Boldore (Relic Passage) carrying TM39 Rock Tomb.',
                'Taunt can stop Sticky Web if you act in time. Challenge Ribombee holds a Focus Sash. Rock Blast can hit again after the Sash activates. Rock Tomb alone cannot knock it out from full HP.',
            ),
        ],
    ),
    dict(
        part='I', key='elesa', title='Chapter 4: Nimbasa City Gym — Elesa',
        badge='Bolt Badge', theme='#eab308', split='Nimbasa City', cap=30,
        location='Nimbasa City Gym', reward='Bolt Badge · Eelektrossite · TM72 Volt Switch · Lv 35 Cap Unlock',
        normal_tid=153, challenge_tid=767, curr_match='Elesa', hint_bank=73,
        gimmick='Electric Terrain (Pincurchin) + Volt Switch pivot chain + Levitate Mega Eelektross + Electric/Fire Zebstrika.',
        prep='Visit Nimbasa’s PokéMart for TM78 Bulldoze, TM115 Stealth Rock, TM31 Brick Break, and TM100 Giga Drain. Explore Desert Resort and Relic Castle beforehand for strong Ground-types.',
        strategies=[
            (
                'Block Volt Switch with Ground-Types',
                'Intimidate Krokorok (Desert Resort), Vibrava (Relic Castle), Gligar, or Excadrill + Rock coverage (TM39 Rock Tomb).',
                'Lead or switch in your Ground-type on predicted Electric moves to stop Volt Switch cold and force Elesa to stay in. Punish Pincurchin and Zebstrika with STAB Bulldoze/Dig, and click Rock moves whenever Emolga switches in.',
            ),
            (
                'Punish Electric Moves with Volt Absorb / Lightning Rod',
                'Lanturn, Jolteon, or Lightning Rod Marowak / Manectric + Lilligant or a neutral heavy hitter for Mega Eelektross.',
                'Bait Electric moves under Electric Terrain and pivot into your Volt Absorb or Lightning Rod user for free healing or +1 Special Attack boosts. Save Lilligant or your strongest neutral STAB attacker to break Electric Terrain momentum and drop Levitate Mega Eelektross.',
            ),
            (
                'Stealth Rock + Bulky Water/Ground Core',
                'TM115 Stealth Rock lead + bulky Water/Ground (Gastrodon, Quagsire, or Palpitoad).',
                'Set Stealth Rock on Turn 1 to chip Emolga, Zebstrika, and every Volt Switch pivot throughout the fight. Anchor with a bulky Water/Ground Pokémon that resists Zebstrika’s Fire coverage and blocks Electric STAB completely.',
            ),
        ],
    ),
    dict(
        part='I', key='clay', title='Chapter 5: Driftveil City Gym — Clay',
        badge='Quake Badge', theme='#a16207', split='Driftveil City', cap=35,
        location='Driftveil City Gym', reward='Quake Badge · Excadrite · Lv 41 Cap Unlock',
        normal_tid=158, challenge_tid=768, curr_match='Clay', hint_bank=108,
        gimmick='Hippowdon sets sand. Excadrill has Sand Rush before Mega Evolution and Piercing Drill afterward.',
        prep='Stock up on TM100 Giga Drain, TM111 Drain Punch, and TM05 Roar at Driftveil/Nimbasa PokéMarts—and check Route 5 if you want Scyther (evolves with your Virbank Metal Coat) or Ferroseed.',
        strategies=[
            (
                'Grass-Type Sweep vs. Seismitoad & Sand',
                'Lilligant (Route 16), Roselia (TM100 Giga Drain), Breloom, or Iron Barbs Ferroseed (Route 5).',
                'Bring your Grass-type in safely on Seismitoad or Hippowdon to crush Seismitoad for 4× super-effective damage while resisting Earthquake. When Mega Excadrill enters, pivot to a Fighting or Fire teammate so you don’t take Iron Head.',
            ),
            (
                'Overwrite Sandstorm & Revenge-KO Excadrill',
                'Rain Dance / Sunny Day user (Azumarill, Palpitoad, Politoed, or Ninetales) + priority Aqua Jet or Mach Punch.',
                'Replace sand with rain to boost Water attacks. Use Aqua Jet for priority. Don’t rely on Protect against contact moves from Mega Excadrill.',
            ),
            (
                'Switch into a Ground move',
                'Bring a Flying type or a Pokémon with Levitate. Check the ability before switching.',
                'Watch for Rock Slide from Excadrill if you bring a Flying type. A burn cuts its physical damage, but Swords Dance can offset that drop.',
            ),
        ],
    ),
    dict(
        part='I', key='skyla', title='Chapter 6: Mistralton City Gym — Skyla',
        badge='Jet Badge', theme='#0284c7', split='Mistralton City', cap=41,
        location='Mistralton City Gym', reward='Jet Badge · Altarianite · Lv 47 Cap Unlock',
        normal_tid=155, challenge_tid=769, curr_match='Skyla', hint_bank=127,
        gimmick='Tailwind speed control + No Guard Hurricane Swanna + Volt Switch Kilowattrel + Dragon/Fairy Mega Altaria (Challenge adds Braviary).',
        prep='Upgrade your TMs at Mistralton’s PokéMart—TM80 Rock Slide, TM72 Volt Switch, TM61 Will-O-Wisp, and TM107 Roost are all available now. Chargestone Cave and Route 6 offer strong Electric and Steel picks.',
        strategies=[
            (
                'Electric/Steel Wall & Volt Switch Loop',
                'Magnezone (Virbank Magnemite evolved in Chargestone Cave), Galvantula, or Electivire with TM72 Volt Switch.',
                'Lead Magnezone to take 1/4 damage from Flying and resist Fairy STAB from Mega Altaria. Blast Swanna and Skarmory with Thunderbolt/Volt Switch, and keep an answer ready for Talonflame’s Flare Blitz and Challenge Braviary’s Close Combat.',
            ),
            (
                'Flip Tailwind with Trick Room',
                'Slowbro, Bronzong, or Cofagrigus with Trick Room + slow bulky Rock/Ice attackers (Gigalith, Ferrothorn).',
                'Let Skyla burn a turn setting Tailwind, then answer with Trick Room. For the next 5 turns, Skyla’s speed boost works against her—sweep cleanly with slow Rock Slide and Ice Beam heavyweights moving first.',
            ),
            (
                'Stealth Rock Chip + Ice Priority',
                'Sturdy Gigalith (TM115 Stealth Rock + TM80 Rock Slide) + Ice Shard user (Mamoswine or Weavile).',
                'Lead Gigalith to get Stealth Rock up Turn 1 (slicing 25% off every Flying switch-in) and threaten immediate Rock Slide KOs. Stall out Tailwind turns with Protect, then pick off weakened aces with priority Ice Shard.',
            ),
        ],
    ),
    dict(
        part='I', key='drayden', title='Chapter 7: Opelucid City Gym — Drayden',
        badge='Legend Badge', theme='#4f46e5', split='Opelucid City', cap=47,
        location='Opelucid City Gym', reward='Legend Badge · Drampanite · Lv 52 Cap Unlock',
        normal_tid=159, challenge_tid=770, curr_match='Drayden', hint_bank=140,
        gimmick='Mega Drampa special nuke + Dragon/Water Goodra + Dragon/Steel Iron Head ace Haxorus (punishes pure Fairy spam!).',
        prep='Grab the Ice Stone and Dawn Stone along Route 7 and Reversal Mountain, and pick up TM61 Will-O-Wisp, TM107 Roost, and TM89 U-turn from Mistralton’s PokéMart.',
        strategies=[
            (
                'Fairy + Ground Tag Team',
                'A strong Fairy-type (Clefable, Gardevoir, Togekiss, or Azumarill) + a Ground breaker (Excadrill, Krookodile, or Mamoswine).',
                'Use your Fairy-type to wall Dragon STABs and tear through Druddigon and Mega Drampa. The moment Dragon/Steel Haxorus hits the field, hard-switch to your Ground-type to tank Iron Head and OHKO back with Earthquake.',
            ),
            (
                'Ice Priority & Fighting Coverage',
                'Weavile (Route 11 Sneasel), Mamoswine, or Alolan Ninetales + Fighting or Ground coverage.',
                'Pressure Drayden’s Dragons with 2×–4× Ice STAB, keeping Ice Shard ready to stop +1 Dragon Dance Haxorus or Flygon before they move. Use Brick Break or Earthquake to break through Mega Drampa and Steel-typed Haxorus.',
            ),
            (
                'Burn & Roar Setup Denial',
                'Jellicent with TM61 Will-O-Wisp + Skarmory (Reversal Mountain) with TM05 Roar and TM107 Roost.',
                'Burn physical Dragons like Haxorus and Druddigon with Will-O-Wisp to halve their Attack (charging Jellicent’s Hex to 130 BP). Whenever Drayden tries to stack Dragon Dance, switch in Skarmory and click Roar to erase every boost.',
            ),
        ],
    ),
    dict(
        part='I', key='marlon', title='Chapter 8: Humilau City Gym — Marlon',
        badge='Wave Badge', theme='#0891b2', split='Humilau City', cap=52,
        location='Humilau City Gym', reward='Wave Badge · Starminite · Victory Road Path',
        normal_tid=160, challenge_tid=771, curr_match='Marlon', hint_bank=190,
        gimmick='Rain offense + Swift Swim Barraskewda + Mega Starmie speed pressure + bulky Cursed Body/Water Absorb ace Jellicent.',
        prep='Stock up on TM75 Swords Dance, TM90 Substitute, TM06 Toxic, and TM92 Trick Room at Humilau/Opelucid PokéMarts before diving into the gym.',
        strategies=[
            (
                'Water-Immune Wall & Boost',
                'Storm Drain Gastrodon (Castelia Sewers Shellos), Water Absorb Lapras/Vaporeon, or Dry Skin Heliolisk.',
                'Switch your Water-immune anchor directly into Marlon’s Rain-boosted Scalds and Liquidations to heal for free or rack up +1 Special Attack boosts on Gastrodon. Wall Barraskewda and Carracosta while firing back Earth Power or Thunderbolt.',
            ),
            (
                'Cancel Rain & Sweep with Grass/Electric',
                'Drought Torkoal (Reversal Mountain), Abomasnow, or Tyranitar + Amoonguss / Eelektross / Electric sweeper.',
                'Switch in your weather setter immediately to clear Rain—cutting Swift Swim Barraskewda’s Speed in half and removing the 1.5× Water boost. Follow up with Grass, Freeze-Dry, or Electric attacks to clear the whole gym.',
            ),
            (
                'Dark/Ghost Finisher for Jellicent & Starmie',
                'A Dark or Ghost attacker carrying Knock Off or TM117 Dark Pulse (e.g., Krookodile, Weavile, or Chandelure).',
                'Preserve your Dark/Ghost breaker specifically for Mega Starmie and bulky Jellicent in the back. Strip Jellicent’s item with Knock Off or chunk it with Dark Pulse before Recover and Scald burns can stall you out.',
            ),
        ],
    ),

    # ==================== PART II: TEAM PLASMA & UNOVA LEAGUE ====================
    dict(
        part='II', part_title='Part II — Team Plasma Climax & Unova Pokémon League',
        key='colress', title='Chapter 9: Plasma Frigate — Scientist Colress',
        badge='Plasma Boss', theme='#2563eb', split='Plasma Frigate', cap=55,
        location='Plasma Frigate', reward='Metagrossite · Master Ball Path',
        normal_tid=344, challenge_tid=931, curr_match='Colress', hint_bank=None,
        gimmick='Sturdy / Volt-Turn Steel core anchored by Mega Metagross, Magnezone, and analytic/hazard disruption.',
        prep='Pack multi-hit or Mold Breaker answers for Sturdy Magnezone and watch out for Volt Switch momentum. Stock Full Restores and Fire/Ground TMs before boarding.',
        strategies=[
            (
                'Mold Breaker Ground + Fire Sweep',
                'Mold Breaker Excadrill (Relic Passage Drilbur) paired with Volcarona (Relic Castle).',
                'Use Mold Breaker Excadrill’s Earthquake to ignore Rotom/Vikavolt’s Levitate AND Magnezone’s Sturdy for clean one-shots. Bring in Volcarona to roast Steel walls and Klinklang with Fire STAB.',
            ),
            (
                'Dark/Ghost Check for Mega Metagross',
                'Chandelure (Celestial Tower), Bisharp/Kingambit, Hydreigon, or Rotom-Heat + Will-O-Wisp (TM61).',
                'Save your Dark/Ghost or Fire-type specifically for Mega Metagross—resisting Meteor Mash and Zen Headbutt lets you land a burn or super-effective Crunch/Shadow Ball without losing a teammate.',
            ),
            (
                'Drain Punch Bruiser Sustain',
                'Conkeldurr, Lucario, or Scrafty carrying TM111 Drain Punch.',
                'Lead your bulky Fighting-type against Colress’s non-Psychic Steel slots (Magnezone, Klinklang) and spam Drain Punch to stay healthy through neutral Steel hits while breaking through Sturdy and Air Balloons.',
            ),
        ],
    ),
    dict(
        part='II', key='ghetsis', title='Chapter 10: Giant Chasm — Team Plasma Boss Ghetsis',
        badge='Plasma Climax', theme='#1e3a8a', split='Giant Chasm', cap=57,
        location='Giant Chasm (Inner Cave)', reward='Malamarite · Victory Road Unlocked',
        normal_tid=345, challenge_tid=932, curr_match='Ghetsis', hint_bank=None,
        gimmick='Contrary Mega Malamar (Superpower boosts Atk+Def!) + Life Orb Hydreigon + Cofagrigus Mummy disruption.',
        prep='Pack at least one fast Bug move or U-turn specifically for Mega Malamar—letting Contrary Superpower snowball even once can wipe an unprepared team.',
        strategies=[
            (
                'Instant 4× Bug KO on Mega Malamar',
                'Volcarona, Scizor, or Mienshao with TM89 U-turn.',
                'Keep your Bug or U-turn user healthy for Mega Malamar’s entry. Because Dark/Psychic is 4× weak to Bug, one Bug Buzz, X-Scissor, or U-turn deletes Mega Malamar before Contrary Superpower can stack Defense and Attack.',
            ),
            (
                'Fairy + Ground Core for Hydreigon & Toxicroak',
                'Gardevoir, Togekiss, or Azumarill paired with a fast Ground attacker.',
                'Switch your Fairy-type into Hydreigon to wall its Dragon and Dark STABs and OHKO back with Moonblast or Dazzling Gleam. Immediately pivot to your Ground attacker whenever Poison-typed Toxicroak comes out.',
            ),
            (
                'Special Attackers vs. Cofagrigus + Boost Reset',
                'Special attacker (Chandelure, Gardevoir) + Haze / Clear Smog / Defiant Bisharp.',
                'Never click contact moves into Cofagrigus unless you don’t mind losing your ability to Mummy—burn it down with special attacks instead, and keep Clear Smog or Haze ready in case Mega Malamar sneaks in a boost.',
            ),
        ],
    ),
    dict(
        part='II', key='shauntal', title='Chapter 11: Unova Elite Four — Shauntal',
        badge='Elite Four · SW', theme='#7e22ce', split='Unova League', cap=60,
        location='Unova Pokémon League (SW Chamber)', reward='1 of 4 League Chambers Cleared',
        normal_tid=38, challenge_tid=772, curr_match='Shauntal', hint_bank=156,
        gimmick='Will-O-Wisp + Hex 130 BP bursts + Mega Chandelure nuke + Mummy/Levitate utility (Challenge adds Infiltrator Dragapult & Defiant Annihilape).',
        prep='Visit the Pokémon League Lobby PokéMart for unlimited Evolution Stones/Items, ₽1,200 Ethers, and ₽1,200 Rare Candies—and grab ₽1,000 Heart Scales, Ability Capsules, and Lum Berries at Driftveil / Shopping Mall Nine.',
        strategies=[
            (
                'Fast Dark-Type Knock Off Sweep',
                'Weavile, Kingambit, Krookodile, or Tyranitar holding Lum Berry (with Knock Off / Crunch / Sucker Punch).',
                'Lead your Dark-type to resist Ghost STABs and punch straight through Cofagrigus, Golurk, and Mega Chandelure. Holding a Lum Berry lets you cure a Turn-1 Will-O-Wisp and keep swinging at full Attack.',
            ),
            (
                'Guts Burn-Punish Breaker',
                'Guts Conkeldurr, Heracross, or Ursaring with Knock Off / Facade / Payback.',
                'Bait Shauntal’s Will-O-Wisp onto your Guts user to activate a +50% Attack boost instead of suffering an Attack cut—then crush her Ghost walls with boosted dark/coverage moves.',
            ),
            (
                'Normal/Dark Pivot Loop',
                'Snorlax, Blissey, or Obstagoon paired with a Ghost/Fighting resist.',
                'Switch your Normal-type in freely on predicted Shadow Ball or Hex turns for zero damage, forcing Shauntal to click lower-accuracy Focus Blast or coverage moves you can safely pivot around.',
            ),
        ],
    ),
    dict(
        part='II', key='grimsley', title='Chapter 12: Unova Elite Four — Grimsley',
        badge='Elite Four · NW', theme='#334155', split='Unova League', cap=60,
        location='Unova Pokémon League (NW Chamber)', reward='1 of 4 League Chambers Cleared',
        normal_tid=40, challenge_tid=773, curr_match='Grimsley', hint_bank=156,
        gimmick='Prankster Liepard disruption, Knock Off pressure, Intimidate Krookodile/Scrafty, Life Orb Houndoom & Magic Bounce Mega Absol (Challenge adds Scarf Moxie Krookodile, Technician Weavile & Supreme Overlord Kingambit).',
        prep='Avoid relying on fragile held items against Knock Off, and bring Substitute, Will-O-Wisp, or Fighting priority to check Mega Absol and Challenge Kingambit’s Sucker Punch cleanly.',
        strategies=[
            (
                'Bulky Fighting Drain Punch Core',
                'Mienshao (Route 16), Lucario (Floccesy Riolu), or Conkeldurr with TM111 Drain Punch / Mach Punch.',
                'Resist every Dark attack—including Sucker Punch—while healing off chip damage with Drain Punch. Use priority Mach Punch to drop Houndoom, Weavile, Kingambit, and Mega Absol before they snowball.',
            ),
            (
                'Fairy-Type Dark-Wall + Fire/Ground Partner',
                'Togekiss (Route 14), Azumarill, or Sylveon + Ground or Fighting coverage for Houndoom & Challenge Kingambit.',
                'Switch your Fairy-type into Krookodile, Scrafty, or Liepard to shut down their Dark STABs and OHKO with Moonblast/Dazzling Gleam. Keep a Ground or Water partner ready for Houndoom (Normal) and Fighting/Fire for Kingambit (Challenge).',
            ),
            (
                'Outplay Sucker Punch with Status & Substitute',
                'TM90 Substitute, TM61 Will-O-Wisp, or TM75 Swords Dance on your lead sweeper.',
                'Remember that Sucker Punch fails completely if you select a non-attacking move! Click Substitute, Swords Dance, or Will-O-Wisp on Grimsley’s Sucker Punch turns to gain free setup or burns, then sweep behind safety.',
            ),
        ],
    ),
    dict(
        part='II', key='marshal', title='Chapter 13: Unova Elite Four — Marshal',
        badge='Elite Four · SE', theme='#ea580c', split='Unova League', cap=60,
        location='Unova Pokémon League (SE Chamber)', reward='1 of 4 League Chambers Cleared',
        normal_tid=39, challenge_tid=774, curr_match='Marshal', hint_bank=156,
        gimmick='Flame Orb Guts Conkeldurr + Adaptability Mega Lucario + Sturdy/Rock coverage punishing fragile Flying-types (Challenge adds White Herb Unburden Hawlucha & Defiant Annihilape).',
        prep='Every Fighting threat here carries Rock Slide, Stone Edge, or Ice Punch—pair your Psychic/Flying sweepers with a Ghost or Steel pivot and Stealth Rock to break Sawk’s Sturdy.',
        strategies=[
            (
                'Ghost & Fairy Physical Fortress',
                'Chandelure or Jellicent with TM61 Will-O-Wisp. Keep Togekiss for Flying damage.',
                'Switch your Ghost-type in freely on Close Combat for zero damage, burn Marshal’s heavy physical attackers (watch Flame Orb Guts Conkeldurr!), and let Togekiss clean up Throh, Sawk, and Challenge Hawlucha with Air Slash / Dazzling Gleam.',
            ),
            (
                'Stealth Rock + Fast Psychic Sweep',
                'Stealth Rock lead (TM115) + fast Psychic attacker (Gardevoir, Alakazam, Espeon, or Starmie).',
                'Drop Stealth Rock on Turn 1 to shatter Sawk’s Sturdy before it even enters. Once Sturdy is broken, bring in your fast Psychic sweeper to OHKO Marshal’s slower Fighting slots one after another.',
            ),
            (
                'Priority Check for Mega Lucario & Challenge Hawlucha',
                'Ice Shard (Weavile/Mamoswine), Mach Punch (Conkeldurr), or Gale Wings Brave Bird (Talonflame).',
                'Mega Lucario hits hard on the special side with Adaptability Aura Sphere & Flash Cannon, and on Challenge Mode Hawlucha doubles its Speed via White Herb Unburden—keep priority or a bulky Fire/Ground check ready.',
            ),
        ],
    ),
    dict(
        part='II', key='caitlin', title='Chapter 14: Unova Elite Four — Caitlin',
        badge='Elite Four · NE', theme='#db2777', split='Unova League', cap=60,
        location='Unova Pokémon League (NE Chamber)', reward='1 of 4 League Chambers Cleared',
        normal_tid=41, challenge_tid=775, curr_match='Caitlin', hint_bank=156,
        gimmick='Calm Mind setup sweepers (Musharna / Sigilyph / Reuniclus / Metagross) + Pixilate Mega Gardevoir (Challenge adds Psychic Surge Indeedee & Competitive Gothitelle).',
        prep='On Challenge Mode, Indeedee’s Psychic Terrain blocks Sucker Punch and Shadow Sneak against grounded Pokémon—rely on naturally fast Dark attackers or bulky Steel/Bug pivots instead.',
        strategies=[
            (
                'Fast Dark-Type Physical Breaker',
                'Weavile (Route 11), Hydreigon, or Kingambit with Knock Off / Crunch / Night Slash.',
                'Take advantage of Dark’s immunity to Psychic and Psyshock to come in safely and target Caitlin’s lower Defense stats with physical Dark moves. Watch out for Moonblast on Musharna/Mega Gardevoir and Focus Blast on Reuniclus.',
            ),
            (
                'Steel/Bug U-turn Pivot Core',
                'Scizor with TM89 U-turn. Volcarona can use Bug Buzz instead.',
                'Resist Psychic and Fairy coverage while firing super-effective Bug moves. Best of all, U-turn pressures Challenge Gothitelle without triggering Competitive stat drops while chunking Caitlin’s Psychic walls.',
            ),
            (
                'Roar / Haze Setup Reset',
                'TM05 Roar, Haze, or Clear Smog on a specially bulky teammate.',
                'Never let Magic Guard Reuniclus stack multiple Calm Minds—phaze it out immediately with Roar or wipe its boosts with Haze before it becomes unbreakable.',
            ),
        ],
    ),
    dict(
        part='II', key='iris', title='Chapter 15: Unova Champion — Iris',
        badge='Unova Champion', theme='#d946ef', split='Unova League Summit', cap=62,
        location='Unova Pokémon League Summit', reward='Hall of Fame · Johto Ferry (Olivine City) Unlocked!',
        normal_tid=341, challenge_tid=776, curr_match='Iris', hint_bank=165,
        gimmick='Full Dragon-core climax: Hydreigon, Goodra, Mega Salamence, Multiscale Dragonite, and Dragon/Steel Haxorus (Druddigon on Normal; Kommo-o on Challenge).',
        prep='Heal to full before entering the Champion chamber and check your held items (Focus Sash, Leftovers, Lum Berries). Stealth Rock is your single highest-value Turn-1 move here.',
        strategies=[
            (
                'Stealth Rock + Ice Shard Execution',
                'Stealth Rock setter (Ferrothorn, Excadrill, or Mamoswine) + Weavile or Mamoswine with Ice Shard.',
                'Stealth Rock chips Salamence on entry. Dragonite wears Heavy-Duty Boots, so break Multiscale with direct damage. Use Ice Shard to finish a weakened Dragonite.',
            ),
            (
                'Fairy + Steel Defensive Pivot',
                'Clefable (Route 13) or Togekiss (Route 14) paired with Ferrothorn (Route 5), Excadrill, or Metagross.',
                'Use your Fairy-type to shut down Hydreigon, Druddigon/Kommo-o, and Salamence’s Dragon STABs, then pivot cleanly to your Steel-type whenever Iron Head Haxorus or Goodra’s coverage comes out.',
            ),
            (
                'Quiver Dance / Dragon Dance Setup Sweep',
                'Volcarona, Gyarados, or Dragonite holding Lum Berry or Leftovers.',
                'Wait for a favorable matchup like Goodra or Druddigon, grab 1–2 setup boosts safely, and sweep Iris’s back line before Mega Salamence and Dragonite can move first.',
            ),
        ],
    ),

    # ==================== PART III: JOHTO POST-GAME EXPEDITION ====================
    dict(
        part='III', part_title='Part III — Johto Post-Game Expedition & Mt. Silver',
        key='chuck', title='Chapter 16: Johto Act I — Cianwood Gym (Chuck)',
        badge='Storm Badge', theme='#c2410c', split='Johto Act I', cap=66,
        location='Cianwood City Gym (First Johto Gym after Olivine Ferry)', reward='Storm Badge · Route to Olivine Lighthouse & Cure',
        normal_tid=1059, challenge_tid=933, curr_match=None, hint_bank=754,
        gimmick='High-tempo Fighting brawlers packing relentless priority (Vacuum Wave / Bullet Punch / Fake Out) and heavy physical wallbreaking.',
        prep='After arriving in Olivine City, Surf west to Cianwood City first (Route 38 opens once Amphy is cured). Stock up on Psychic, Fairy, and Ghost coverage.',
        strategies=[
            (
                'Psychic Terrain Priority Shutdown',
                'Psychic Surge Indeedee or Tapu Lele with Expanding Force / Psychic + Dazzling Gleam.',
                'Lead your Psychic Terrain setter to disable Chuck’s Bullet Punch and Fake Out priority completely on grounded targets, then hammer his Fighting squad with terrain-boosted Psychic STABs.',
            ),
            (
                'Ghost & Fairy Physical Pivot',
                'Gholdengo, Flutter Mane, Mimikyu, or Togekiss (with Roost + Air Slash / Moonblast).',
                'Switch in cleanly on predicted Close Combat or Drain Punch turns for zero or quarter damage, then punish Chuck’s physical fighters before they can recover.',
            ),
            (
                'Deny Belly Drum',
                'Sigilyph from the Dreamyard with Energy Ball.',
                'Pressure Poliwrath immediately with Energy Ball. Keep Sigilyph away from Ice Punch. Intimidate can trigger Defiant on Annihilape.',
            ),
        ],
        johto_counters=[
            ('Togekiss', 'Route 14 / Togepi + Shiny Stone', 'Serene Grace', ['Air Slash', 'Dazzling Gleam', 'Roost'], '4× resists Fighting and out-sustains Chuck’s physical attackers.'),
            ('Indeedee', 'Johto / Postgame Wild', 'Psychic Surge', ['Expanding Force', 'Dazzling Gleam', 'Protect'], 'Psychic Terrain blocks priority against grounded targets.'),
            ('Gholdengo', 'Postgame Evolution', 'Good as Gold', ['Make It Rain', 'Shadow Ball', 'Recover'], 'Immune to Fighting STAB and status moves while walling physical hits.'),
        ],
    ),
    dict(
        part='III', key='jasmine', title='Chapter 17: Johto Act I — Olivine Gym (Jasmine)',
        badge='Mineral Badge', theme='#475569', split='Johto Act I', cap=68,
        location='Olivine City Gym (After Healing Amphy)', reward='Mineral Badge · TM101 · Route 38 Opens',
        normal_tid=1061, challenge_tid=934, curr_match=None, hint_bank=749,
        gimmick='Iron-wall Steel fortress: Rocky Helmet Skarmory lead, Magnezone, Tinkaton, Kingambit, Gholdengo & Mega Steelix.',
        prep='Hit Skarmory with special Fire or Electric attacks to avoid Rocky Helmet. Break Magnezone’s Air Balloon before relying on Ground attacks.',
        strategies=[
            (
                'No-Contact Special Fire Sweep',
                'Volcarona (Relic Castle), Chandelure, Chi-Yu, or Heatran with Flamethrower / Fiery Dance / Overheat.',
                'Lead or switch in your special Fire attacker to roast Skarmory, Gholdengo, Kingambit, and Mega Steelix without ever triggering Skarmory’s Rocky Helmet damage.',
            ),
            (
                'Ground & Fighting Wallbreaking Core',
                'Great Tusk, Garchomp, or Excadrill paired with a Fire or Electric teammate for Skarmory.',
                'Clear Skarmory first. Pop Magnezone’s Air Balloon. Tinkaton holds a Sitrus Berry and is vulnerable to Ground immediately. Zebstrika can use Overheat against Magnezone, then High Horsepower.',
            ),
            (
                'Bulky Water/Ground Burn Attrition',
                'Gastrodon, Swampert, or Rotom-Wash with Scald / Earth Power + Will-O-Wisp support.',
                'Absorb Magnezone’s Electric hits and Mega Steelix’s Ground attacks with your bulky Water/Ground or Levitate tank, fry Skarmory with Electric coverage, and land a burn on Kingambit to neutralize its Sucker Punch endgame.',
            ),
        ],
        johto_counters=[
            ('Volcarona', 'Relic Castle (catch Larvesta)', 'Flame Body', ['Fiery Dance', 'Bug Buzz', 'Quiver Dance'], 'Zero-contact special Fire nukes melt Skarmory, Gholdengo & Mega Steelix.'),
            ('Great Tusk', 'Postgame Wild', 'Protosynthesis', ['Headlong Rush', 'Close Combat', 'Rapid Spin'], 'Clears Skarmory’s hazards and OHKOs Magnezone, Kingambit & Steelix.'),
            ('Rotom', 'Postgame Wild (Heat Form)', 'Levitate', ['Overheat', 'Volt Switch', 'Will-O-Wisp'], 'Resists Steel, immune to Ground, fries Skarmory and pivots safely.'),
        ],
    ),
    dict(
        part='III', key='morty', title='Chapter 18: Johto Act I — Ecruteak Gym (Morty)',
        badge='Fog Badge', theme='#6d28d9', split='Johto Act I', cap=70,
        location='Ecruteak City Gym', reward='Fog Badge · Dusk Stone · Opens West & East Johto Gyms',
        normal_tid=1070, challenge_tid=935, curr_match=None, hint_bank=771,
        gimmick='Ghost/Fighting Dusknoir, Ghost/Fairy Mismagius, plus Shadow Tag Mega Gengar.',
        prep='Beating Morty opens both halves of Johto—you can head West (Falkner → Bugsy → Whitney) or East (Pryce → Clair) in whichever order you prefer. Bring U-turn or Volt Switch to escape Mega Gengar’s Shadow Tag.',
        strategies=[
            (
                'Fast Dark & Priority Mega Gengar Check',
                'Kingambit (Route 9 Pawniard), Weavile, or Roaring Moon with Sucker Punch / Knock Off / Iron Head.',
                'Keep Kingambit or Weavile healthy strictly for Mega Gengar so Shadow Tag never traps a passive teammate. Sucker Punch drops Mega Gengar immediately, while Iron Head handles Ghost/Fairy Mismagius.',
            ),
            (
                'Sand-Boosted Ghost Tank',
                'Sand Stream Tyranitar or Hisuian Zoroark with Crunch / Pursuit / Earthquake.',
                'Switch in on predicted Shadow Ball turns—Sandstorm gives Tyranitar +50% Special Defense to shrug off Mismagius and Mega Gengar while retaliating with super-effective Crunch.',
            ),
            (
                'U-turn / Volt Switch Shadow Tag Escape',
                'Scizor (Route 5 Scyther + Metal Coat) or fast pivots with U-turn, Volt Switch, or Flip Turn.',
                'Remember that switching moves bypass Shadow Tag! Click U-turn or Volt Switch whenever Mega Gengar tries to trap a teammate, chipping it while safely bringing in your Dark or Bullet Punch finisher.',
            ),
        ],
        johto_counters=[
            ('Tyranitar', 'Johto / Unova Wild (catch Larvitar)', 'Sand Stream', ['Crunch', 'Pursuit', 'Earthquake'], 'Sand SpD boost tanks Mismagius & Gengar while Crunch crushes Ghosts.'),
            ('Kingambit', 'Route 9 (catch Pawniard)', 'Supreme Overlord', ['Kowtow Cleave', 'Sucker Punch', 'Iron Head'], 'Sucker Punch OHKOs Mega Gengar; Iron Head smashes Ghost/Fairy Mismagius.'),
            ('Scizor', 'Route 5 (Scyther + Metal Coat)', 'Technician', ['Bullet Punch', 'U-turn', 'Knock Off'], 'U-turn escapes Shadow Tag and Bullet Punch deletes Mismagius.'),
        ],
    ),
    dict(
        part='III', key='falkner', title='Chapter 19: Johto Act II (West) — Violet Gym (Falkner)',
        badge='Zephyr Badge', theme='#38bdf8', split='Johto Act II', cap=72,
        location='Violet City Gym', reward='Zephyr Badge',
        normal_tid=1086, challenge_tid=936, curr_match=None, hint_bank=783,
        gimmick='Tailwind offense powered by Fighting/Flying Staraptor and fast Flying wallbreakers.',
        prep='Bring Stealth Rock and a sturdy Electric or Steel resist—Falkner’s Tailwind hits hard if you try to trade blow-for-blow with fragile sweepers.',
        strategies=[
            (
                'Electric/Steel Wall & Volt Switch',
                'Magnezone (Virbank Magnemite), Zapdos, or Rotom-Wash with Thunderbolt / Volt Switch.',
                'Lead your Electric/Steel wall to shrug off Brave Bird and Air Slash while firing super-effective Electric STABs. Watch for Staraptor’s Close Combat by pivoting to Zapdos or a Ghost/Fairy teammate.',
            ),
            (
                'Turn-1 Stealth Rock + Bulky Ice/Rock',
                'Mamoswine (Giant Chasm Swinub), Tyranitar, or Rhyperior with Stealth Rock, Ice Shard, and Stone Edge.',
                'Set Stealth Rock on Turn 1 to slice 25–50% off every switch-in, then out-muscle Tailwind turns with bulky Rock/Ice attackers and priority Ice Shard.',
            ),
            (
                'Trick Room Speed Flip',
                'Trick Room setter (Slowbro, Bronzong, or Porygon2) + slow Rock Slide / Ice Beam breakers.',
                'Turn Falkner’s Tailwind into a liability by setting Trick Room—your slow defensive tanks move first for 5 turns and sweep cleanly.',
            ),
        ],
        johto_counters=[
            ('Magnezone', 'Virbank Complex (catch Magnemite)', 'Sturdy', ['Thunderbolt', 'Volt Switch', 'Flash Cannon'], '4× resists Flying and pivots through Falkner’s entire roster.'),
            ('Zapdos', 'Johto / Static Legendary', 'Static', ['Thunderbolt', 'Roost', 'Heat Wave'], 'Resists Flying and Fighting (Staraptor!) while punishing contact with Static.'),
            ('Mamoswine', 'Giant Chasm (catch Swinub)', 'Thick Fat', ['Icicle Crash', 'Ice Shard', 'Stealth Rock'], 'Sets Stealth Rock and revenge-kills Tailwind threats with Ice Shard.'),
        ],
    ),
    dict(
        part='III', key='bugsy', title='Chapter 20: Johto Act II (West) — Azalea Gym (Bugsy)',
        badge='Hive Badge', theme='#84cc16', split='Johto Act II', cap=74,
        location='Azalea Town Gym', reward='Hive Badge',
        normal_tid=1108, challenge_tid=937, curr_match=None, hint_bank=798,
        gimmick='Hyper-offensive Bug swarm featuring Bug/Dragon Yanmega, hazards/pivots, Mega Heracross Skill Link, and Choice Band Scizor finisher.',
        prep='Stealth Rock and Fire/Flying attackers tear right through Bugsy’s lineup—pack Heavy-Duty Boots or Flying-types to shrug off Sticky Web.',
        strategies=[
            (
                'Fire/Flying Aerial Domination',
                'Charizard, Talonflame (Route 19 Fletchling), Ho-Oh, or Moltres.',
                'Lead your Fire/Flying attacker to ignore Sticky Web and take 1/4 damage from Bug STABs. Priority Gale Wings Brave Bird outruns Speed Boost Yanmega and deletes Mega Heracross, while Fire STAB OHKOs Choice Band Scizor instantly.',
            ),
            (
                'Stealth Rock + Rock/Ice Pressure',
                'Heatran (Reversal Mountain) or Tyranitar with Stealth Rock + Rock/Ice coverage.',
                'Get Stealth Rock up on Turn 1 to strip up to 50% HP from Bugsy’s Bugs on entry, then close out with Stone Edge or Magma Storm.',
            ),
            (
                'Steel/Fairy Wall vs. Bug/Dragon Yanmega',
                'Corviknight (Rookidee), Heatran, or Tinkaton with recovery or Fire coverage.',
                'Wall Bug/Dragon Yanmega’s dual STABs completely with a Steel/Fairy or Steel/Flying anchor, stopping its Speed Boost momentum cold.',
            ),
        ],
        johto_counters=[
            ('Heatran', 'Reversal Mountain (Static Legendary)', 'Flash Fire', ['Magma Storm', 'Earth Power', 'Stealth Rock'], '4× resists Bug & Steel, sets Stealth Rock, melts Choice Band Scizor.'),
            ('Talonflame', 'Route 19 (catch Fletchling)', 'Gale Wings', ['Brave Bird', 'Flare Blitz', 'Roost'], 'Priority Flying & Fire STABs outrun Speed Boost Yanmega and punish Mega Heracross.'),
            ('Corviknight', 'Route 20 / Johto Wild (catch Rookidee)', 'Mirror Armor', ['Brave Bird', 'Body Press', 'Roost'], 'Walls Choice Band Scizor & physical bugs while bouncing back Defense drops.'),
        ],
    ),
    dict(
        part='III', key='whitney', title='Chapter 21: Johto Act II (West) — Goldenrod Gym (Whitney)',
        badge='Plain Badge', theme='#ec4899', split='Johto Act II', cap=78,
        location='Goldenrod City Gym', reward='Plain Badge · Silk Scarf',
        normal_tid=1141, challenge_tid=939, curr_match=None, hint_bank=819,
        gimmick='Normal-type stall & offense featuring Normal/Fighting Lopunny, bulky tanks, and iconic ace Miltank.',
        prep='Remember Scrappy lets Whitney’s Normal moves hit Ghost-types! Bring hard-hitting Fighting attackers, Knock Off, and Will-O-Wisp to break her bulk.',
        strategies=[
            (
                'Heavy Fighting Wallbreaker',
                'Lucario with Aura Sphere and Meteor Mash, plus Annihilape with Close Combat.',
                'Aim Aura Sphere at Bewear to bypass Fluffy and Rocky Helmet. Save Meteor Mash for Clefable and avoid its Flamethrower. Use Close Combat before Miltank stacks Curse.',
            ),
            (
                'Knock Off + Burn Stall-Break',
                'Knock Off user + Will-O-Wisp + a setup sweeper (Bulk Up / Calm Mind).',
                'Knock Off strips Miltank’s Leftovers. Burn it to weaken Body Slam, but watch for Earthquake. Avoid wasting burns on Magic Guard Clefable.',
            ),
            (
                'Iron Barbs / Rocky Helmet Contact Punish',
                'Ferrothorn (Route 5 Ferroseed), Garchomp, or Skarmory holding Rocky Helmet.',
                'Punish Body Slam with Rocky Helmet. Switch out of Fighting attacks and watch for Clefable’s Flamethrower.',
            ),
        ],
        johto_counters=[
            ('Lucario', 'Victory Road (Sector 2)', 'Inner Focus', ['Aura Sphere', 'Meteor Mash', 'ExtremeSpeed'], 'Use special Fighting damage against Bewear and Steel damage against Clefable.'),
            ('Ferrothorn', 'Route 5 / Chargestone Cave (catch Ferroseed)', 'Iron Barbs', ['Body Press', 'Knock Off', 'Leech Seed'], 'Resists Normal, strips recovery items, and punishes contact moves.'),
            ('Conkeldurr', 'Virbank Complex / Relic Passage (catch Timburr)', 'Guts', ['Drain Punch', 'Mach Punch', 'Knock Off'], 'Shrugs off Body Slam paralysis and crushes every Normal tank.'),
        ],
    ),
    dict(
        part='III', key='pryce', title='Chapter 22: Johto Act II (East) — Mahogany Gym (Pryce)',
        badge='Glacier Badge', theme='#06b6d4', split='Johto Act II', cap=76,
        location='Mahogany Town Gym', reward='Glacier Badge',
        normal_tid=1153, challenge_tid=938, curr_match=None, hint_bank=835,
        gimmick='Snow Warning Mega Abomasnow setting Snow (+50% Ice Def) & Aurora Veil for Slush Rush Arctozolt, Weavile, and Thick Fat Mamoswine.',
        prep='Bring Brick Break or Psychic Fangs to shatter Aurora Veil in one hit, or pack a Sun/Sand/Rain weather setter to cancel Snow on Turn 1.',
        strategies=[
            (
                'Cancel Snow & Sweep with Fire/Fighting',
                'Drought Torkoal (Reversal Mountain), Ninetales, or Tyranitar + Fire/Fighting sweepers.',
                'Switch in your weather setter immediately after Mega Abomasnow sets Snow—without Snow, Aurora Veil fails completely, Ice-types lose their +50% Defense boost, and Slush Rush Arctozolt loses double Speed.',
            ),
            (
                'Shatter Aurora Veil with Brick Break / Infiltrator',
                'Technician Scizor (Brick Break + Bullet Punch), Lucario, or Infiltrator Dragapult / Chandelure.',
                'Click Brick Break the turn Aurora Veil goes up to shatter both screens immediately, then pick off Weavile and Mega Abomasnow with priority Bullet Punch (or ignore Veil outright with Infiltrator).',
            ),
            (
                'Bulky Steel/Water Freeze Wall',
                'Empoleon (Water/Steel), Heatran, or Rotom-Heat with Water/Fighting/Steel coverage.',
                'Resist Ice STAB for 1/4 damage while answering Thick Fat Mamoswine cleanly with Surf or Fighting coverage instead of wasted Fire attacks.',
            ),
        ],
        johto_counters=[
            ('Scizor', 'Route 5 (Scyther + Metal Coat)', 'Technician', ['Bullet Punch', 'Brick Break', 'U-turn'], 'Brick Break shatters Aurora Veil; priority Bullet Punch deletes Weavile & Abomasnow.'),
            ('Torkoal', 'Reversal Mountain', 'Drought', ['Lava Plume', 'Body Press', 'Rapid Spin'], 'Cancels Snow immediately so Aurora Veil fails & Slush Rush turns off.'),
            ('Empoleon', 'Postgame Wild (catch Piplup)', 'Competitive', ['Surf', 'Flash Cannon', 'Roost'], '4× resists Ice STAB and cleanly answers Thick Fat Mamoswine.'),
        ],
    ),
    dict(
        part='III', key='clair', title='Chapter 23: Johto Act II (East) — Blackthorn Gym (Clair)',
        badge='Rising Badge', theme='#4338ca', split='Johto Act II', cap=80,
        location='Blackthorn City Gym', reward='Rising Badge · TM110 Dragon Pulse · Johto League Opens',
        normal_tid=1213, challenge_tid=940, curr_match=None, hint_bank=845,
        gimmick='Mythical Dragon gauntlet: Mega Dragalge (Poison/Dragon punishes Fairies!), Garchomp, and swift Crit/Rain ace Kingdra.',
        prep='Unlike typical Dragon gyms, Poison/Dragon Mega Dragalge melts pure Fairies with Sludge Bomb—pair your Fairy-type with a Steel or Ground partner.',
        strategies=[
            (
                'Steel/Ground + Fairy Tag Team',
                'Excadrill (Relic Passage Drilbur) or Metagross paired with Primarina, Togekiss, or Azumarill.',
                'Use your Fairy-type to wall Garchomp and Kingdra, then immediately hard-switch to Excadrill or Metagross when Mega Dragalge enters—you are immune to Sludge Bomb, resist Dragon, and OHKO back with Earthquake or Psychic Fangs.',
            ),
            (
                'Freeze-Dry & Fast Ice Sweep',
                'Alolan Ninetales, Lapras, or Arctozolt carrying Freeze-Dry + Ice Beam / Moonblast.',
                'Freeze-Dry hits Water/Dragon Kingdra for devastating 4× super-effective damage while standard Ice STAB deletes Garchomp—just keep a Ground switch-in ready for Mega Dragalge.',
            ),
            (
                'Speed Control & Revenge Killers',
                'Tailwind / Trick Room support or a Choice Scarf Dragon/Ice attacker.',
                'Match Clair’s fast Dragons by setting your own speed control early so Kingdra and Garchomp never get free first strikes.',
            ),
        ],
        johto_counters=[
            ('Alolan Ninetales', 'Postgame Wild (Alolan Vulpix + Ice Stone)', 'Snow Warning', ['Blizzard', 'Freeze-Dry', 'Moonblast'], 'Freeze-Dry 4× OHKOs Kingdra; Moonblast & Blizzard wreck Garchomp.'),
            ('Excadrill', 'Relic Passage (catch Drilbur)', 'Mold Breaker', ['Earthquake', 'Iron Head', 'Rapid Spin'], 'Immune to Poison, resists Dragon, and destroys Mega Dragalge cleanly.'),
            ('Primarina', 'Postgame Wild (catch Popplio)', 'Liquid Voice', ['Moonblast', 'Ice Beam', 'Psychic'], 'Water/Fairy walls Kingdra while Psychic checks Mega Dragalge.'),
        ],
    ),
    dict(
        part='III', key='will', title='Chapter 24: Johto Elite Four — Will',
        badge='Johto E4 · #1', theme='#ec4899', split='Indigo Plateau', cap=90,
        location='Indigo Plateau (Room 1)', reward='1 of 4 Johto League Chambers',
        normal_tid=1237, challenge_tid=943, curr_match=None, hint_bank=None,
        gimmick='Stealth Rock Reflect Bronzong, Magic Bounce Xatu, Armor Tail Farigiraf, Speed Boost Focus Sash Espathra, Life Orb Latios & Mega Slowbro.',
        prep='Stock Ethers, Full Restores, and tailor held items—the Johto League climbs from Lv 87 to Champion Lance’s Lv 91 Dragonite under the Lv 90 cap.',
        strategies=[
            (
                'Dark-Type Psychic Immunity Sweep',
                'Kingambit, Hydreigon, Weavile, or Tyranitar with Knock Off / Dark Pulse / Crunch.',
                'Switch in freely on Psychic STABs for zero damage and pressure Bronzong, Xatu, and Latios immediately before Reflect or Speed Boost Espathra can snowball.',
            ),
            (
                'Fast Bug/Ghost Wallbreakers',
                'Volcarona, Gholdengo, or Dragapult with Shadow Ball / Bug Buzz / Nasty Plot.',
                'Outspeed Will’s bulky Psychic setters and punch straight through Calm Mind—Good as Gold on Gholdengo also blanks all status trickery.',
            ),
            (
                'Steel Pivot + Roar Disruption',
                'Bulky Steel-type + TM05 Roar or Toxic.',
                'Force Slowbro and bulky Calm Mind walls off the field before they accumulate boosts, keeping momentum firmly on your side.',
            ),
        ],
        johto_counters=[
            ('Hydreigon', 'Victory Road (catch Deino)', 'Levitate', ['Dark Pulse', 'Flash Cannon', 'U-turn'], 'Immune to Psychic & Ground while pivoting cleanly through Will’s team.'),
            ('Gholdengo', 'Postgame Evolution', 'Good as Gold', ['Shadow Ball', 'Make It Rain', 'Nasty Plot'], 'Resists Psychic & Fairy while ignoring all status trickery.'),
            ('Weavile', 'Giant Chasm / Route 11 (Sneasel + Razor Claw)', 'Technician', ['Knock Off', 'Triple Axel', 'Ice Shard'], 'Outspeeds and 1–2HKOs nearly every Psychic lead.'),
        ],
    ),
    dict(
        part='III', key='koga', title='Chapter 25: Johto Elite Four — Koga',
        badge='Johto E4 · #2', theme='#7e22ce', split='Indigo Plateau', cap=90,
        location='Indigo Plateau (Room 2)', reward='2 of 4 Johto League Chambers',
        normal_tid=1238, challenge_tid=944, curr_match=None, hint_bank=None,
        gimmick='Toxic Debris Glimmora lead, Speed Boost Scolipede, Levitate Weezing, Poison Puppeteer Pecharunt, Mega Beedrill & Choice Band Crobat.',
        prep='Steel types ignore Poison damage. A grounded Poison type can remove Toxic Spikes for the team.',
        strategies=[
            (
                'Poison-Immune Steel/Ground Sweep',
                'Chimecho with Flash Cannon, Extrasensory and Recover.',
                'Use special attacks on Glimmora to avoid Toxic Debris. Flash Cannon works, but a physical Steel attack still triggers the ability. Watch for Earth Power.',
            ),
            (
                'Fast Psychic Burst',
                'Alakazam, Espeon, or Tapu Lele with Psychic / Psyshock.',
                'Hit hard on Turn 1 to drop Glimmora (break Focus Sash!), Weezing, and Crobat before hazards or Speed Boost Scolipede can get rolling.',
            ),
            (
                'Poison Heal / Magic Guard Anti-Chip',
                'Poison Heal Gliscor (Route 11 Gligar), Magic Guard Reuniclus (Route 9), or Clefable.',
                'Magic Guard ignores poison damage. A grounded Poison type can remove Toxic Spikes for the whole team.',
            ),
        ],
        johto_counters=[
            ('Gliscor', 'Route 11 (Gligar + Razor Fang)', 'Poison Heal', ['Earthquake', 'Facade', 'Protect'], 'Heals from Toxic instead of taking damage and demolishes Poison-types.'),
            ('Metagross', 'Giant Chasm (Metang) / Mt. Silver (Beldum)', 'Clear Body', ['Psychic Fangs', 'Earthquake', 'Bullet Punch'], 'Immune to Poison and hits every slot super-effectively.'),
            ('Reuniclus', 'Route 9 (catch Solosis)', 'Magic Guard', ['Psychic', 'Focus Blast', 'Recover'], 'Ignores Toxic & hazards while sweeping Koga’s Poison lineup.'),
        ],
    ),
    dict(
        part='III', key='bruno', title='Chapter 26: Johto Elite Four — Bruno',
        badge='Johto E4 · #3', theme='#c2410c', split='Indigo Plateau', cap=90,
        location='Indigo Plateau (Room 3)', reward='3 of 4 Johto League Chambers',
        normal_tid=1239, challenge_tid=945, curr_match=None, hint_bank=None,
        gimmick='Heavy-hitting Fighting gauntlet: Sitrus Berry Hitmontop, Mega Lucario, Defiant Annihilape, Assault Vest Iron Hands, Rocky Helmet Buzzwole & Choice Band No Guard Machamp.',
        prep='Pair a Fairy or Psychic special attacker with a bulky Water/Flying physical wall to absorb Choice Band Stone Edge and Supercell Slam—and beware Defiant on Annihilape if you bring Intimidate!',
        strategies=[
            (
                'Fairy & Psychic Special Blitz',
                'Flutter Mane, Gardevoir, or Alakazam carrying Moonblast & Psychic.',
                'Target Bruno’s low-SpD bruisers (Buzzwole, Machamp, Iron Hands) immediately—Moonblast and Psychic crush his physical heavyweights before Choice Band Close Combat connects.',
            ),
            (
                'Bulky Water/Steel Physical Wall',
                'Regenerator Slowbro, Skarmory (Reversal Mountain), or Pelipper with Scald / Body Press / Roost.',
                'Absorb Stone Edge, Close Combat, and Buzzwole’s Leech Life comfortably while fishing for Scald burns or chipping Bruno down with Body Press and Psychic (watch Iron Hands’s Supercell Slam!).',
            ),
            (
                'Ghost Immunity + Setup',
                'Gholdengo or Dragapult with Nasty Plot / Dragon Dance.',
                'Come in freely on Close Combat turns for zero damage, grab a quick boost, and sweep before Machamp’s Knock Off or Annihilape’s Rage Fist can trade back.',
            ),
        ],
        johto_counters=[
            ('Slowbro', 'Johto / Unova Wild (catch Slowpoke)', 'Regenerator', ['Psychic', 'Scald', 'Slack Off'], 'Resists Fighting & Steel, shrugs off Stone Edge, heals on switch.'),
            ('Gardevoir', 'Route 20 / Johto Wild (catch Ralts)', 'Trace', ['Moonblast', 'Psychic', 'Focus Blast'], 'OHKOs Buzzwole, Machamp, Annihilape & Iron Hands on the special side.'),
            ('Skarmory', 'Reversal Mountain', 'Sturdy', ['Brave Bird', 'Body Press', 'Roost'], 'Physical fortress that walls Machamp, Hitmontop & Buzzwole.'),
        ],
    ),
    dict(
        part='III', key='karen', title='Chapter 27: Johto Elite Four — Karen',
        badge='Johto E4 · #4', theme='#1e293b', split='Indigo Plateau', cap=90,
        location='Indigo Plateau (Room 4)', reward='4 of 4 Johto League Chambers — Champion Lance Awaits!',
        normal_tid=1242, challenge_tid=946, curr_match=None, hint_bank=None,
        gimmick='Prankster Dual-Screens Grimmsnarl lead setting up Focus Sash Weavile, Life Orb Moxie Honchkrow, Darkrai, Mega Houndoom & Leftovers Toxic Umbreon.',
        prep='Bring Brick Break or Psychic Fangs to shatter Grimmsnarl’s Light Clay screens, and keep a Water/Fairy or bulky Fighting teammate healthy specifically for Mega Houndoom.',
        strategies=[
            (
                'Bulky Fighting Drain Punch Core',
                'Conkeldurr, Iron Hands, Urshifu, or Lucario with Drain Punch / Close Combat / Extreme Speed.',
                'Resist Karen’s Dark attacks while punching through Umbreon, Weavile, and Mega Houndoom—use priority Mach Punch or Extreme Speed to pick off fragile sweepers before they strike.',
            ),
            (
                'Water/Fairy Mega Houndoom Wall',
                'Primarina or Azumarill carrying Moonblast & Sparkling Aria / Aqua Jet.',
                'Switch in cleanly on Mega Houndoom—Water/Fairy resists BOTH Fire and Dark STABs, shutting down Karen’s ace and Honchkrow at the same time.',
            ),
            (
                'Shut Down Umbreon with Taunt / Encore',
                'Any fast teammate carrying TM12 Taunt or Encore.',
                'Click Taunt immediately against Umbreon to stop Moonlight, Toxic, and Protect stall loops cold, turning it into free setup bait for your sweeper.',
            ),
        ],
        johto_counters=[
            ('Primarina', 'Postgame Wild (catch Popplio)', 'Liquid Voice', ['Moonblast', 'Sparkling Aria', 'Calm Mind'], 'Resists Fire & Dark — completely blanks Mega Houndoom & Umbreon.'),
            ('Urshifu', 'Floccesy Town Postgame Gift (Champion Alder)', 'Unseen Fist', ['Close Combat', 'Surging Strikes', 'U-turn'], 'Breaks right through Protect/stall and crushes Dark-types.'),
            ('Lucario', 'Floccesy Ranch (catch Riolu)', 'Inner Focus', ['Close Combat', 'Aura Sphere', 'Extreme Speed'], '4× resists Dark and picks off fragile Weavile & Houndoom.'),
        ],
    ),
    dict(
        part='III', key='lance', title='Chapter 28: Johto Champion — Lance',
        badge='Johto Champion', theme='#b91c1c', split='Indigo Plateau Summit', cap=90,
        location='Indigo Plateau Champion Chamber', reward='Johto Hall of Fame · Mt. Silver Summit Opens!',
        normal_tid=1243, challenge_tid=947, curr_match=None, hint_bank=None,
        gimmick='Ultimate Dragon assault: Dragon Dance Mega Gyarados, Focus Sash Spikes Garchomp, Expert Belt Baxcalibur, Choice Band Roaring Moon, Salamence & Heavy-Duty Boots Multiscale Dragonite.',
        prep='Stealth Rock chips Mega Gyarados and Baxcalibur for 25% on entry—and remember Dragonite holds Heavy-Duty Boots, so pack multi-hit Ice moves (Triple Axel / Icicle Spear) or priority chip to break Multiscale!',
        strategies=[
            (
                'Stealth Rock + Multi-Hit / Priority Ice Sweep',
                'Mamoswine (Giant Chasm Mamoswine / Ice Path Swinub), Weavile (Triple Axel), or Baxcalibur with Ice Shard.',
                'Stealth Rock chips Garchomp on entry. Dragonite wears Heavy-Duty Boots, so use direct damage to break Multiscale. Follow up with an Ice attack.',
            ),
            (
                'Fairy + Steel Dual Core',
                'Primarina, Togekiss, or Sylveon paired with Corviknight, Skarmory, or Rotom-Wash.',
                'Use your Fairy-type to wall Choice Band Roaring Moon, Garchomp, and Salamence’s Draco Meteor, and pivot to Rotom-Wash or Corviknight to burn Mega Gyarados, Baxcalibur, and Dragonite.',
            ),
            (
                'Bulky Rock/Steel Anchor',
                'Sand Stream Tyranitar or Aggron carrying Stone Edge & Ice Punch.',
                'Chip Focus Sash Garchomp with Sandstorm, resist Flying and Dark STABs, and threaten massive Stone Edge / Ice Punch KOs across Lance’s entire Dragon roster.',
            ),
        ],
        johto_counters=[
            ('Mamoswine', 'Giant Chasm (Mamoswine) / Ice Path (Swinub)', 'Thick Fat', ['Stealth Rock', 'Icicle Crash', 'Ice Shard'], 'Set Stealth Rock to chip Garchomp. Use Ice Shard against a weakened Dragonite.'),
            ('Rotom', 'Postgame Wild (Wash Form)', 'Levitate', ['Volt Switch', 'Hydro Pump', 'Will-O-Wisp'], 'Walls Gyarados & Baxcalibur while burning physical Dragons like Roaring Moon & Dragonite.'),
            ('Weavile', 'Giant Chasm / Route 11 (Sneasel + Razor Claw)', 'Technician', ['Triple Axel', 'Knock Off', 'Ice Shard'], 'Triple Axel can break Multiscale or Focus Sash and hit again if the next strike lands.'),
        ],
    ),
    dict(
        part='III', key='red', title='Chapter 29: Mt. Silver Summit — Living Legend Red',
        badge='Ultimate Boss', theme='#dc2626', split='Mt. Silver Peak', cap=95,
        location='Mt. Silver Peak (Final Challenge)', reward='True Completion of Boundless Black 2 Redux!',
        normal_tid=834, challenge_tid=948, curr_match=None, hint_bank=None,
        gimmick='Lv 93–96 Kanto dream team: Curse Snorlax, Chlorophyll Venusaur, White Herb Shell Smash Blastoise, Expert Belt Mewtwo, Underdog Light Ball Pikachu & Drought Mega Charizard Y.',
        prep='Venusaur can use Sunny Day itself. Mega Charizard Y also sets sun with Drought, doubling Chlorophyll Venusaur’s Speed and supercharging SolarBeam/Weather Ball—pack Stealth Rock, a weather override, and a Dark/Ghost answer for Mewtwo!',
        strategies=[
            (
                'Cancel Sun & Punish with Stealth Rock',
                'Sand Stream Tyranitar with Stone Edge or Pelipper to replace sun. Bring a Stealth Rock setter.',
                'Set Stealth Rock before Charizard arrives. Replace sun after Drought activates and watch for SolarBeam before bringing in a Rock type.',
            ),
            (
                'Carry your Johto team forward',
                'Bastiodon from Falkner, Zebstrika from Jasmine and Annihilape from Whitney.',
                'From Lv 72, 68 and 72 they need 73 levels combined to reach Lv 95. Use Rock Wrecker against Charizard, Thunderbolt against Blastoise and Close Combat against Snorlax. Bring them in safely.',
            ),
            (
                'Dragon Anti-Starter Core',
                'Garchomp (Victory Road Gabite), Dragapult (Mt. Silver 3F), or Dragonite with Earthquake & Dragon STAB.',
                'Scout coverage first. Dragon Pulse threatens other Dragons, and Grass Knot punishes heavy Ground types. Expect Blastoise to move first. Bring Lanturn in safely and use Thunderbolt. A White Herb restores both defenses after Shell Smash.',
            ),
            (
                'Ground/Fighting Wallbreaker vs. Pikachu & Snorlax',
                'A Ground type to intercept Volt Tackle and Kommo-o with Close Combat for Snorlax.',
                'Only switch a Ground type into a predicted Electric attack. Pikachu carries Grass Knot. Bring Kommo-o in safely against Snorlax and apply pressure with Close Combat. Curse raises Defense.',
            ),
        ],
        johto_counters=[
            ('Tyranitar', 'Rock Peak Chamber / Johto Wild (catch Larvitar)', 'Sand Stream', ['Stealth Rock', 'Stone Edge', 'Crunch'], 'Replace sun after Drought and threaten Charizard with Stone Edge. Avoid SolarBeam.'),
            ('Garchomp', 'Victory Road (catch Gabite)', 'Rough Skin', ['Earthquake', 'Dragon Claw', 'Rock Slide'], 'Blocks Volt Tackle but must scout Grass Knot and Dragon Pulse.'),
            ('Dragapult', 'Mt. Silver 3F (catch Dreepy)', 'Infiltrator', ['Dragon Darts', 'Shadow Ball', 'U-turn'], 'Resists Fire and Water but must respect boosted Speed and priority.'),
        ],
    ),
]


def render_type_badge(tp: str) -> str:
    col = TYPE_COLORS.get(tp, '#64748b')
    return f'<span class="type-pill" style="background:{col}">{html.escape(tp.upper())}</span>'


def main():
    rom_base = ndspy.rom.NintendoDSRom.fromFile(str(REPO / BASE_ENHANCED_ROM))
    rom_redux = ndspy.rom.NintendoDSRom.fromFile(str(REPO / 'build' / 'bb2_enhanced_redux.nds'))
    lut = BB2Lookup(rom_base)

    n016_b = ndspy.narc.NARC(rom_base.files[rom_base.filenames.idOf('a/0/1/6')])
    n016_r = ndspy.narc.NARC(rom_redux.files[rom_redux.filenames.idOf('a/0/1/6')])
    n021_r = ndspy.narc.NARC(rom_redux.files[rom_redux.filenames.idOf('a/0/2/1')])

    unova = json.loads((REPO / 'data/redux/trainers_unova.json').read_text(encoding='utf-8'))['trainers']
    johto = json.loads((REPO / 'data/redux/trainers_johto.json').read_text(encoding='utf-8'))['trainers']
    tr_by_id = {int(t['id']): t for t in unova + johto}
    for _t_src in unova + johto:
        _ch_plan = _t_src.get('challenge')
        if not (_ch_plan and _ch_plan.get('party_id') and _ch_plan.get('sets')):
            continue
        _cpid = int(_ch_plan['party_id'])
        if _cpid in tr_by_id:
            continue
        _c_mons = []
        for _pm, _cs in zip(_t_src['pokemon'], _ch_plan['sets']):
            _m_copy = dict(_pm)
            if _cs.get('moves'):
                _m_copy['moves'] = list(_cs['moves'])
            if 'item' in _cs:
                _m_copy['item'] = _cs['item']
            for _k_ov in ('level', 'ability', 'form', 'species'):
                if _cs.get(_k_ov) is not None:
                    _m_copy[_k_ov] = int(_cs[_k_ov]) if _k_ov in ('level', 'form') else _cs[_k_ov]
            _c_mons.append(_m_copy)
        _c_rec = dict(_t_src)
        _c_rec['id'] = _cpid
        _c_rec['mode'] = 'Challenge'
        _c_rec['pokemon'] = _c_mons
        tr_by_id[_cpid] = _c_rec
    curr_list = json.loads((REPO / 'data/redux/curriculum.json').read_text(encoding='utf-8'))['milestones']
    hints = json.loads((REPO / 'data/redux/dialogue_hints.json').read_text(encoding='utf-8'))['hints']
    hint_by_bank = {}
    for h in hints:
        if 'alt line' not in h['gym']:
            hint_by_bank[int(h['bank_id'])] = h['text']

    def get_types(species: str, form: int = 0) -> tuple[list[str], bool]:
        try:
            sid = lut.species_id(species)
            pidx = get_personal_entry_idx(n016_r, sid, form)
            pb = read_personal(bytes(n016_b.files[pidx]))
            pr = read_personal(bytes(n016_r.files[pidx]))
            tps = [TYPES[pr['type1']]] if pr['type1'] == pr['type2'] else [TYPES[pr['type1']], TYPES[pr['type2']]]
            retyped = (pb['type1'], pb['type2']) != (pr['type1'], pr['type2'])
            return tps, retyped
        except Exception:
            return ['Normal'], False

    def get_move_pill(mv_name: str) -> str:
        try:
            mid = lut.move_id(mv_name)
            m = read_move(bytes(n021_r.files[mid]))
            tp = TYPES[m['type']] if m['type'] < len(TYPES) else 'Normal'
            cat_s, cat_c = CAT_LABELS.get(m['category'], ('STAT', '#64748b'))
            bp = f"{m['power']}" if m['power'] > 0 else '—'
            col = TYPE_COLORS.get(tp, '#64748b')
            return (
                f'<div class="move-chip" style="border-left:4px solid {col}">'
                f'<span class="mv-name">{html.escape(mv_name)}</span>'
                f'<span class="mv-meta"><span class="mv-cat" style="background:{cat_c}">{cat_s}</span>'
                f'<span class="mv-bp">{bp}</span></span></div>'
            )
        except Exception:
            return f'<div class="move-chip"><span class="mv-name">{html.escape(mv_name)}</span></div>'

    def render_roster_grid(tr: dict, mode_label: str) -> str:
        cards = []
        n_mons = len(tr['pokemon'])
        for idx, p in enumerate(tr['pokemon']):
            sp = p['species']
            fm = int(p.get('form', 0))
            it = p.get('item') or ''
            lv = int(p['level'])
            ab = p.get('ability') or (f"Slot {p['ability_slot']}" if p.get('ability_slot') else 'Default')
            tps, retyped = get_types(sp, fm)
            _, _, is_mega = showdown_slug(sp, fm, it)
            is_ace = (idx == n_mons - 1)
            role_tag = 'ACE' if is_ace else ('LEAD' if idx == 0 else f'#{idx+1}')
            extra_badges = []
            if is_mega:
                extra_badges.append('<span class="mega-ribbon">MEGA EVO</span>')
            if retyped:
                extra_badges.append('<span class="retype-ribbon">★ REDUX RETYPE</span>')
            moves_html = ''.join(get_move_pill(mv) for mv in p.get('moves', []))
            cards.append(f'''
            <div class="mon-card {'is-ace' if is_ace else ''} {'is-mega' if is_mega else ''}">
              <div class="mon-top">
                <span class="slot-badge {'ace' if is_ace else ''}">{role_tag}</span>
                <span class="lv-badge">Lv. {lv}</span>
              </div>
              <div class="mon-art-box">
                {sprite_img(sp, fm, it, 84, 'poke-art')}
                <div class="mon-ribbons">{''.join(extra_badges)}</div>
              </div>
              <div class="mon-name">{html.escape(format_mon_name(sp, fm))}</div>
              <div class="mon-types">{''.join(render_type_badge(t) for t in tps)}</div>
              <div class="mon-info">
                <div><strong>Ability:</strong> {html.escape(str(ab))}</div>
                <div><strong>Item:</strong> <span class="item-txt">{html.escape(it) if it else 'None'}</span></div>
              </div>
              <div class="move-grid">{moves_html}</div>
            </div>''')
        return f'<div class="roster-grid">{"".join(cards)}</div>'

    toc_html = []
    chapters_html = []
    cur_part = None

    for ch in CHAPTER_META:
        if ch.get('part_title') and ch['part'] != cur_part:
            cur_part = ch['part']
            toc_html.append(f'<div class="toc-part">{html.escape(ch["part_title"])}</div>')
            chapters_html.append(f'<div class="part-divider" id="part-{ch["part"]}"><span>{html.escape(ch["part_title"])}</span></div>')

        toc_html.append(
            f'<a class="toc-link" href="#ch-{ch["key"]}">'
            f'<span class="toc-dot" style="background:{ch["theme"]}"></span>'
            f'<span class="toc-name">{html.escape(ch["title"].split("—")[-1].strip())}</span>'
            f'<span class="toc-cap">Lv {ch["cap"]}</span></a>'
        )

        tr_norm = tr_by_id[ch['normal_tid']]
        tr_chal = tr_by_id[ch['challenge_tid']] if ch['challenge_tid'] else None
        fmt_str = tr_norm.get('format', 'Single')

        # Briefing text
        hint_raw = hint_by_bank.get(ch['hint_bank']) if ch['hint_bank'] else None
        if hint_raw and ch['hint_bank'] == 156:
            # Extract just the relevant E4 chamber / Iris block from Plaza Statue
            pages = hint_raw.split('[PAGE]')
            key_u = ch['key'].capitalize()
            matched = [pg for pg in pages if key_u.lower() in pg.lower()]
            hint_raw = matched[0] if matched else hint_raw
        hint_clean = hint_raw.replace('[PAGE]\n', '<br><br>').replace('[SCROLL]\n', ' ').replace('\n', ' ').strip() if hint_raw else None

        # Counterplay Pokémon cards (curriculum.json for Unova, johto_counters for Johto)
        sol_cards = []
        if ch['curr_match']:
            c_entry = next((m for m in curr_list if ch['curr_match'].lower() in m['name'].lower()), None)
            if c_entry:
                for sol in c_entry['intended_solutions']:
                    sp = sol['species']
                    fm = int(sol.get('form', 0))
                    tps, retyped = get_types(sp, fm)
                    ab_s = sol.get('ability', 'Slot 1/2')
                    mvs_s = ', '.join(sol.get('moves', []))
                    tm_s = f" + {sol['tm']}" if sol.get('tm') else ''
                    sol_cards.append(f'''
                    <div class="counter-card">
                      <div class="counter-art">{sprite_img(sp, fm, '', 66, 'counter-img')}</div>
                      <div class="counter-body">
                        <div class="counter-head">
                          <strong>{html.escape(sp)}</strong>
                          <span class="tier-tag">Tier {sol.get('tier', 1)} · ≥5% Wild</span>
                        </div>
                        <div class="counter-types">{''.join(render_type_badge(t) for t in tps)}{' <span class="mini-retype">★ Retype</span>' if retyped else ''}</div>
                        <div class="counter-line"><strong>Where:</strong> {html.escape(sol.get('source', ''))}</div>
                        <div class="counter-line"><strong>Kit:</strong> {html.escape(mvs_s)}{html.escape(tm_s)} <em>({html.escape(ab_s)})</em></div>
                        <div class="counter-why">{html.escape(sol.get('role', ''))}</div>
                      </div>
                    </div>''')
        else:
            for sp, src, ab_s, mvs_l, why in ch.get('johto_counters', []):
                # Resolve regional prefix if any
                fm = 1 if sp.startswith(('Alolan ', 'Hisuian ', 'Galarian ')) else 0
                sp_clean = sp.replace('Alolan ', '').replace('Hisuian ', '').replace('Galarian ', '')
                tps, retyped = get_types(sp_clean, fm)
                sol_cards.append(f'''
                <div class="counter-card">
                  <div class="counter-art">{sprite_img(sp_clean, fm, '', 66, 'counter-img')}</div>
                  <div class="counter-body">
                    <div class="counter-head">
                      <strong>{html.escape(sp)}</strong>
                      <span class="tier-tag">Recommended Counter</span>
                    </div>
                    <div class="counter-types">{''.join(render_type_badge(t) for t in tps)}{' <span class="mini-retype">★ Retype</span>' if retyped else ''}</div>
                    <div class="counter-line"><strong>Where:</strong> {html.escape(src)}</div>
                    <div class="counter-line"><strong>Kit:</strong> {html.escape(', '.join(mvs_l))} <em>({html.escape(ab_s)})</em></div>
                    <div class="counter-why">{html.escape(why)}</div>
                  </div>
                </div>''')

        strats_html = ''.join(
            f'<div class="strat-box"><div class="strat-head">{html.escape(st_title)}</div><p>{html.escape(st_body)}</p></div>'
            for st_title, st_body in ch['strategies']
        )

        # Mode switcher if Challenge pair exists
        if tr_chal:
            n_norm, n_chal = len(tr_norm['pokemon']), len(tr_chal['pokemon'])
            roster_block = f'''
            <div class="mode-bar">
              <button class="mode-btn active" onclick="switchMode('{ch['key']}','normal',this)">Normal Mode ({n_norm} Pokémon · 0 EVs · Bag Items ON)</button>
              <button class="mode-btn chal" onclick="switchMode('{ch['key']}','challenge',this)">🔥 Challenge Mode ({n_chal} Pokémon · 31 IV / 508 EV · Forced Set · No Bag Items)</button>
            </div>
            <div id="roster-{ch['key']}-normal" class="roster-pane active">{render_roster_grid(tr_norm, 'Normal')}</div>
            <div id="roster-{ch['key']}-challenge" class="roster-pane">
              <div class="chal-alert"><strong>CHALLENGE MODE RULESET:</strong> 31 IVs &amp; 508 Competitive EVs on every slot, Forced Set battle style, and BW2's native <strong>No Bag Items in Trainer Battles</strong> flag enabled! Plan switch-ins and preserve berries/recovery moves.</div>
              {render_roster_grid(tr_chal, 'Challenge')}
            </div>'''
        else:
            n_norm = len(tr_norm['pokemon'])
            roster_block = f'''
            <div class="mode-bar">
              <span class="mode-pill-static">Curated Boss Lineup ({n_norm} Pokémon · {html.escape(fmt_str)} Battle)</span>
            </div>
            <div class="roster-pane active">{render_roster_grid(tr_norm, 'Boss')}</div>'''

        chapters_html.append(f'''
        <article class="chapter-spread" id="ch-{ch['key']}" style="--theme:{ch['theme']}">
          <div class="spread-banner">
            <div class="banner-left">
              <div class="split-kicker">{html.escape(ch['split'])} · {html.escape(ch['location'])} · {html.escape(fmt_str.upper())} BATTLE</div>
              <h2>{html.escape(ch['title'])}</h2>
              <div class="reward-strip"><strong>REWARD:</strong> {html.escape(ch['reward'])}</div>
            </div>
            <div class="banner-right">
              <div class="cap-medallion">
                <span class="cap-lbl">LEVEL CAP</span>
                <span class="cap-num">{ch['cap']}</span>
              </div>
              <div class="portrait-frame">
                {trainer_img(ch['key'], ch['title'])}
                <div class="badge-plate">{html.escape(ch['badge'])}</div>
              </div>
            </div>
          </div>

          <div class="spread-body">
            <div class="intel-row">
              <div class="intel-card gimmick">
                <div class="box-stamp">BOSS SIGNATURE STRATEGY</div>
                <p>{html.escape(ch['gimmick'])}</p>
                <div class="prep-note"><strong>PRE-BATTLE PREP:</strong> {html.escape(ch['prep'])}</div>
              </div>
              {f'<div class="intel-card guide-note"><div class="box-stamp">IN-GAME GYM GUIDE BRIEFING (a/0/0/3)</div><blockquote>“{hint_clean}”</blockquote></div>' if hint_clean else ''}
            </div>

            <h3 class="sec-hdr">Opponent Pokémon Roster</h3>
            {roster_block}

            <h3 class="sec-hdr">Winning Strategies — Multiple Ways to Solve This Battle</h3>
            <div class="strat-grid">{strats_html}</div>

            <h3 class="sec-hdr">Recommended Counterplay Pokémon (Catchable Before This Split)</h3>
            <div class="counter-grid">{''.join(sol_cards)}</div>
          </div>
        </article>''')

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Boundless Black 2 Redux — Official-Style Strategy Guide (All 29 Milestone Battles)</title>
<style>
  :root {{
    --paper: #faf4e6;
    --paper2: #f3ead4;
    --card: #ffffff;
    --ink: #1e2430;
    --muted: #525d70;
    --rule: #d8ccb2;
    --navy: #14213d;
    --gold: #d97706;
    --red: #b91c1c;
    --teal: #0f766e;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #232834 repeating-linear-gradient(45deg, #232834, #232834 12px, #202530 12px, #202530 24px);
    color: var(--ink);
    font-family: "Trebuchet MS", "Avenir Next", "Segoe UI", sans-serif;
    line-height: 1.42;
  }}
  .layout {{ display: grid; grid-template-columns: 270px 1fr; min-height: 100vh; }}

  /* Left Player's Guide Table of Contents */
  aside.toc {{
    background: linear-gradient(180deg, #111827, #1b2436);
    color: #e2e8f0;
    border-right: 4px solid #f59e0b;
    padding: 18px 14px 40px;
    position: sticky; top: 0; height: 100vh; overflow-y: auto;
  }}
  .toc-logo {{
    background: linear-gradient(135deg, #b91c1c, #dc2626 55%, #f59e0b);
    border: 2px solid #fde68a; border-radius: 10px; padding: 12px;
    text-align: center; margin-bottom: 14px;
    box-shadow: 0 4px 14px rgba(0,0,0,.35);
  }}
  .toc-logo .edition {{ font-size: 10px; letter-spacing: .16em; text-transform: uppercase; color: #fef3c7; font-weight: 800; }}
  .toc-logo h1 {{ margin: 3px 0 2px; font-size: 16.5px; color: #fff; text-transform: uppercase; letter-spacing: .03em; }}
  .toc-logo .sub {{ font-size: 11px; color: #fde68a; }}
  .toc-part {{
    font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em;
    color: #fbbf24; font-weight: 800; margin: 14px 4px 6px; border-bottom: 1px solid #334155; padding-bottom: 4px;
  }}
  .toc-link {{
    display: flex; align-items: center; gap: 8px; padding: 5px 8px; border-radius: 6px;
    color: #cbd5e1; text-decoration: none; font-size: 12.5px; margin-bottom: 2px;
    transition: background .12s;
  }}
  .toc-link:hover {{ background: rgba(255,255,255,.1); color: #fff; }}
  .toc-dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; border: 1px solid #fff6; }}
  .toc-name {{ flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .toc-cap {{ font-size: 11px; color: #94a3b8; font-weight: 700; }}

  /* Main Magazine Column */
  main.book {{ padding: 26px 34px 80px; max-width: 1240px; width: 100%; margin: 0 auto; }}

  .cover-hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 52%, #7f1d1d 100%);
    color: #fff; border: 4px solid #f59e0b; border-radius: 16px;
    padding: 26px 30px; margin-bottom: 26px;
    box-shadow: 0 12px 32px rgba(0,0,0,.45);
    position: relative; overflow: hidden;
  }}
  .cover-kicker {{
    display: inline-block; background: #f59e0b; color: #111827; font-weight: 900;
    font-size: 11px; letter-spacing: .12em; text-transform: uppercase;
    padding: 3px 10px; border-radius: 4px; margin-bottom: 8px;
  }}
  .cover-hero h1 {{ margin: 0 0 8px; font-size: 32px; letter-spacing: -.01em; text-shadow: 0 2px 6px rgba(0,0,0,.4); }}
  .cover-hero p {{ margin: 0 0 14px; color: #e2e8f0; max-width: 820px; font-size: 14px; }}
  .quick-rules {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px;
  }}
  .rule-chip {{
    background: rgba(255,255,255,.1); border: 1px solid rgba(253,230,138,.4);
    border-radius: 8px; padding: 9px 12px; font-size: 12px; color: #fef3c7;
  }}
  .rule-chip strong {{ display: block; color: #fff; font-size: 12.5px; margin-bottom: 2px; }}

  .part-divider {{
    text-align: center; margin: 34px 0 20px; position: relative;
  }}
  .part-divider::before {{
    content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 3px;
    background: linear-gradient(90deg, transparent, #f59e0b, transparent);
  }}
  .part-divider span {{
    position: relative; background: #14213d; color: #fde68a; border: 2px solid #f59e0b;
    padding: 7px 20px; border-radius: 999px; font-weight: 900; font-size: 14px;
    letter-spacing: .06em; text-transform: uppercase; box-shadow: 0 4px 12px rgba(0,0,0,.35);
  }}

  /* Old-school printed spread card */
  article.chapter-spread {{
    background: var(--paper);
    border: 3px solid var(--navy);
    border-radius: 14px;
    margin-bottom: 30px;
    overflow: hidden;
    box-shadow: 0 10px 26px rgba(0,0,0,.35);
  }}
  .spread-banner {{
    background: linear-gradient(110deg, var(--navy) 0%, var(--theme) 85%);
    color: #fff;
    padding: 16px 22px;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px;
    border-bottom: 4px solid #f59e0b;
  }}
  .split-kicker {{
    font-size: 11px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase;
    color: #fde68a; margin-bottom: 3px;
  }}
  .spread-banner h2 {{ margin: 0 0 6px; font-size: 23px; text-shadow: 0 2px 4px rgba(0,0,0,.35); }}
  .reward-strip {{
    display: inline-block; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.35);
    padding: 4px 10px; border-radius: 6px; font-size: 12px; color: #fef9c3;
  }}
  .banner-right {{ display: flex; align-items: center; gap: 14px; }}
  .cap-medallion {{
    background: radial-gradient(circle at 30% 30%, #fef08a, #d97706);
    color: #111827; border: 3px solid #fff; border-radius: 50%;
    width: 72px; height: 72px; display: flex; flex-direction: column;
    align-items: center; justify-content: center; box-shadow: 0 4px 12px rgba(0,0,0,.35);
  }}
  .cap-lbl {{ font-size: 8.5px; font-weight: 900; letter-spacing: .06em; }}
  .cap-num {{ font-size: 24px; font-weight: 900; line-height: 1; }}
  .portrait-frame {{
    background: linear-gradient(180deg, #fffbeb, #fde68a);
    border: 3px solid #fff; border-radius: 10px; padding: 4px 6px 2px;
    text-align: center; box-shadow: 0 4px 12px rgba(0,0,0,.35);
  }}
  .leader-portrait {{ display: block; image-rendering: pixelated; object-fit: contain; margin: 0 auto; }}
  .badge-plate {{
    background: var(--navy); color: #fde68a; font-size: 10px; font-weight: 800;
    padding: 2px 6px; border-radius: 4px; margin-top: 2px; text-transform: uppercase;
  }}

  .spread-body {{ padding: 18px 22px 22px; }}
  .intel-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .intel-card {{
    background: var(--card); border: 2px solid var(--rule); border-radius: 10px; padding: 12px 15px;
    position: relative;
  }}
  .intel-card.gimmick {{ border-left: 6px solid var(--theme); }}
  .intel-card.guide-note {{ background: #fffbeb; border-color: #f59e0b; border-left: 6px solid #d97706; }}
  .box-stamp {{
    font-size: 10.5px; font-weight: 900; letter-spacing: .1em; text-transform: uppercase;
    color: var(--navy); margin-bottom: 5px;
  }}
  .intel-card p {{ margin: 0 0 8px; font-size: 13.5px; }}
  .prep-note {{ font-size: 12px; color: var(--muted); background: var(--paper2); padding: 6px 9px; border-radius: 6px; }}
  .guide-note blockquote {{ margin: 0; font-size: 13px; font-style: italic; color: #451a03; }}

  h3.sec-hdr {{
    margin: 18px 0 10px; font-size: 14.5px; text-transform: uppercase; letter-spacing: .06em;
    color: var(--navy); border-bottom: 2px solid var(--theme); padding-bottom: 4px;
    display: flex; align-items: center; gap: 8px;
  }}

  /* Mode Switcher */
  .mode-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }}
  .mode-btn {{
    background: var(--paper2); border: 2px solid var(--rule); color: var(--ink);
    padding: 7px 13px; border-radius: 8px; cursor: pointer; font-weight: 800; font-size: 12.5px;
    transition: all .15s;
  }}
  .mode-btn.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
  .mode-btn.chal.active {{ background: #991b1b; border-color: #7f1d1d; color: #fef2f2; }}
  .mode-pill-static {{
    display: inline-block; background: var(--navy); color: #fde68a; font-weight: 800;
    font-size: 12px; padding: 5px 11px; border-radius: 6px;
  }}
  .roster-pane {{ display: none; }}
  .roster-pane.active {{ display: block; }}
  .chal-alert {{
    background: #fef2f2; border: 2px solid #dc2626; border-radius: 8px; padding: 9px 12px;
    margin-bottom: 12px; font-size: 12.5px; color: #7f1d1d;
  }}

  /* Roster Cards */
  .roster-grid {{
    display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 12px;
  }}
  .mon-card {{
    background: var(--card); border: 2px solid var(--rule); border-radius: 10px;
    padding: 10px 11px; display: flex; flex-direction: column;
    box-shadow: 0 2px 6px rgba(0,0,0,.06);
  }}
  .mon-card.is-ace {{ border-color: #d97706; background: linear-gradient(180deg, #fffdf5, #ffffff); }}
  .mon-card.is-mega {{ box-shadow: 0 0 0 2px #a855f7 inset; }}
  .mon-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
  .slot-badge {{
    font-size: 10px; font-weight: 900; padding: 2px 7px; border-radius: 4px;
    background: #e2e8f0; color: #334155; letter-spacing: .05em;
  }}
  .slot-badge.ace {{ background: #d97706; color: #fff; }}
  .lv-badge {{ font-size: 12px; font-weight: 900; color: var(--navy); }}
  .mon-art-box {{
    background: radial-gradient(circle, #f8fafc 35%, #e2e8f0 100%);
    border-radius: 8px; padding: 6px; text-align: center; position: relative;
    min-height: 96px; display: flex; flex-direction: column; align-items: center; justify-content: center;
  }}
  .poke-art {{ object-fit: contain; filter: drop-shadow(0 3px 4px rgba(0,0,0,.22)); }}
  .mon-ribbons {{ display: flex; gap: 4px; flex-wrap: wrap; justify-content: center; margin-top: 2px; }}
  .mega-ribbon {{
    background: linear-gradient(90deg, #9333ea, #ec4899); color: #fff; font-size: 9px;
    font-weight: 900; padding: 2px 6px; border-radius: 999px; letter-spacing: .06em;
  }}
  .retype-ribbon {{
    background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; font-size: 9px;
    font-weight: 900; padding: 1px 6px; border-radius: 999px;
  }}
  .mon-name {{ font-size: 15px; font-weight: 900; text-align: center; margin: 6px 0 3px; color: var(--navy); }}
  .mon-types {{ display: flex; gap: 4px; justify-content: center; margin-bottom: 7px; }}
  .type-pill {{
    color: #fff; font-size: 9.5px; font-weight: 900; padding: 2px 7px; border-radius: 4px;
    letter-spacing: .05em; text-shadow: 0 1px 1px rgba(0,0,0,.35);
  }}
  .mon-info {{
    font-size: 11.5px; color: var(--muted); background: var(--paper); border-radius: 6px;
    padding: 5px 8px; margin-bottom: 7px;
  }}
  .item-txt {{ color: #0f766e; font-weight: 700; }}
  .move-grid {{ display: grid; grid-template-columns: 1fr; gap: 4px; margin-top: auto; }}
  .move-chip {{
    display: flex; justify-content: space-between; align-items: center;
    background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 5px;
    padding: 3px 6px; font-size: 11px;
  }}
  .mv-name {{ font-weight: 700; color: #1e293b; }}
  .mv-meta {{ display: flex; align-items: center; gap: 4px; }}
  .mv-cat {{ color: #fff; font-size: 8.5px; font-weight: 800; padding: 1px 4px; border-radius: 3px; }}
  .mv-bp {{ font-weight: 800; color: #475569; min-width: 22px; text-align: right; }}

  /* Multiple Strategies Playbook */
  .strat-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 11px; margin-bottom: 14px; }}
  .strat-box {{
    background: #f0fdf4; border: 2px solid #86efac; border-top: 5px solid #15803d;
    border-radius: 9px; padding: 10px 13px;
  }}
  .strat-head {{ font-size: 13px; font-weight: 900; color: #14532d; margin-bottom: 4px; }}
  .strat-box p {{ margin: 0; font-size: 12.5px; color: #1e293b; }}

  /* Counterplay Pokémon Cards */
  .counter-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 10px; }}
  .counter-card {{
    background: #fff; border: 2px solid #cbd5e1; border-radius: 10px; padding: 9px 11px;
    display: flex; gap: 11px; align-items: flex-start;
  }}
  .counter-art {{
    background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px;
    width: 74px; height: 74px; flex-shrink: 0; display: flex; align-items: center; justify-content: center;
  }}
  .counter-img {{ object-fit: contain; }}
  .counter-body {{ flex: 1; min-width: 0; }}
  .counter-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .counter-head strong {{ font-size: 14px; color: var(--navy); }}
  .tier-tag {{
    background: #dbeafe; color: #1e40af; font-size: 10px; font-weight: 800;
    padding: 2px 6px; border-radius: 999px;
  }}
  .counter-types {{ display: flex; gap: 4px; align-items: center; margin: 3px 0 5px; }}
  .mini-retype {{ font-size: 10px; font-weight: 800; color: #b45309; }}
  .counter-line {{ font-size: 11.5px; color: #334155; margin-bottom: 2px; }}
  .counter-why {{ font-size: 11.5px; color: #0f766e; font-weight: 700; margin-top: 4px; }}

  @media (max-width: 960px) {{
    .layout {{ grid-template-columns: 1fr; }}
    aside.toc {{ position: static; height: auto; border-right: none; border-bottom: 4px solid #f59e0b; }}
    main.book {{ padding: 16px; }}
  }}
  @media print {{
    aside.toc {{ display: none; }}
    .layout {{ display: block; }}
    body {{ background: #fff; }}
    article.chapter-spread {{ break-inside: avoid; box-shadow: none; }}
  }}
</style>
</head>
<body>
<div class="layout">
  <aside class="toc">
    <div class="toc-logo">
      <div class="edition">Official-Style Player's Guide</div>
      <h1>Boundless Black 2 Redux</h1>
      <div class="sub">All 29 Milestone Battles · Commit 65c9f76</div>
    </div>
    {''.join(toc_html)}
  </aside>

  <main class="book">
    <section class="cover-hero">
      <span class="cover-kicker">Collector's Edition Strategy Guide · Unova &amp; Johto</span>
      <h1>Boundless Black 2 Redux — Complete Milestone Walkthrough</h1>
      <p>
        Every Gym Leader, Team Plasma Boss, Elite Four Member, Champion, and Mt. Silver Legend across
        <strong>Unova (Splits 0–8)</strong> and <strong>Johto (Acts I–III)</strong> — compiled directly from
        <code>build/bb2_enhanced_redux.nds</code> with live Redux typings, Mega Evolutions, Normal vs. Challenge rosters,
        in-game Gym Guide briefings, and <strong>3+ distinct ways to beat every battle</strong>.
      </p>
      <div class="quick-rules">
        <div class="rule-chip"><strong>Battle Scan (L / R in Battle)</strong>Hold L or R on Pokémon/Summary to inspect live opponent stats, abilities, items &amp; moves.</div>
        <div class="rule-chip"><strong>Zero-Grind Counterplay</strong>Every wild species spawns at ≥5% floor; Poké Balls ₽100, Repels ₽10, Heart Scales ₽1,000 in Mart 1!</div>
        <div class="rule-chip"><strong>Difficulty Modes</strong>Easy: Caps OFF · Normal: Edge EXP Caps ON, Bag Items ON · Challenge: Forced Set, 31 IV/508 EV, Native No Bag Items!</div>
        <div class="rule-chip"><strong>Portable PC (SELECT)</strong>Swap team counters anywhere in the overworld with SELECT—zero Pokémon Center backtracking.</div>
      </div>
    </section>

    {''.join(chapters_html)}
  </main>
</div>

<script>
function switchMode(key, mode, btn) {{
  const bar = btn.parentElement;
  bar.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('roster-' + key + '-normal').classList.toggle('active', mode === 'normal');
  document.getElementById('roster-' + key + '-challenge').classList.toggle('active', mode === 'challenge');
}}
</script>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html_doc, encoding='utf-8')
    print(f'Wrote old-school Strategy Guide ({len(html_doc):,} bytes, {len(CHAPTER_META)} milestone chapters) -> {OUT_HTML}')


if __name__ == '__main__':
    main()
