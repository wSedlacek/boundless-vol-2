# Complete ROM-verified directory of every active PokéMart & Shop in Unova & Johto (a/2/8/2 + a/0/5/6).
# Tuple: (mart_id, category, title, subtitle, badge_tag, short_tm_label)
ROM_MART_DIRECTORY: list[tuple[int, str, str, str, str, str]] = [
    # Standard Badge-Scaled PokéMart (available at all 27 Unova & Johto Pokémon Center / Mart counters)
    (0,   'tiers',       'Standard Mart — Tier 0',              'All Pokémon Centers & Johto Marts · Starter stock',                  '0 Badges',        'Standard Mart (0+ Badges)'),
    (1,   'tiers',       'Standard Mart — Tier 1',              'All Pokémon Centers & Johto Marts · Unlocks after Cheren',           '1–2 Badges',      'Standard Mart (1+ Badges)'),
    (2,   'tiers',       'Standard Mart — Tier 2',              'All Pokémon Centers & Johto Marts · Unlocks after Burgh',            '3–4 Badges',      'Standard Mart (3+ Badges)'),
    (3,   'tiers',       'Standard Mart — Tier 3',              'All Pokémon Centers & Johto Marts · Unlocks after Clay',             '5–6 Badges',      'Standard Mart (5+ Badges)'),
    (4,   'tiers',       'Standard Mart — Tier 4',              'All Pokémon Centers & Johto Marts · Unlocks after Drayden',          '7 Badges',        'Standard Mart (7+ Badges)'),
    (5,   'tiers',       'Standard Mart — Tier 5',              'All Pokémon Centers & Pokémon League · Full stones & endgame TMs',   '8 Badges',        'Standard Mart (8 Badges)'),
    # Unova Town Specialty Clerks (2nd Counter inside Pokémon Centers)
    (27,  'unova_towns', 'Aspertia City Mart',                  'Aspertia City Pokémon Center · Balls, Berries & Soothe Bell',                     'Unova Story',     'Aspertia City Mart'),
    (30,  'unova_towns', 'Floccesy Town Mart',                  'Floccesy Town Pokémon Center · Mail stationery',                     'Unova Story',     'Floccesy Town Mart'),
    (28,  'unova_towns', 'Virbank City Mart',                   'Virbank City Pokémon Center · Resist Berries & Terrain Gear',        'Unova Story',     'Virbank City Mart'),
    (9,   'unova_towns', 'Castelia City Mart',                  'Castelia City Pokémon Center · Berries, Black Sludge & SilverPowder','Unova Story',     'Castelia City Mart'),
    (10,  'unova_towns', 'Nimbasa City Mart',                   'Nimbasa City Pokémon Center · Screens & Tactical TMs',               'Unova Story',     'Nimbasa City Mart'),
    (11,  'unova_towns', 'Driftveil City Mart',                 'Driftveil City Pokémon Center · Berries, Weather Rocks & Herbs',      'Unova Story',     'Driftveil City Mart'),
    (12,  'unova_towns', 'Mistralton City Mart',                'Mistralton City Pokémon Center · Weather TMs, Boots & evolution items',              'Unova Story',     'Mistralton City Mart'),
    (31,  'unova_towns', 'Lentimas Town Mart',                  'Lentimas Town Pokémon Center · Choice Items, Focus Sash & Life Orb', 'Unova Story',     'Lentimas Town Mart'),
    (18,  'unova_towns', 'Undella Town Mart',                   'Undella Town Pokémon Center · Resist Berries & Terrain Seeds',       'Unova Story',     'Undella Town Mart'),
    (17,  'unova_towns', 'Lacunosa Town Mart',                  'Lacunosa Town Pokémon Center · High-Power Coverage TMs',             'Unova Story',     'Lacunosa Town Mart'),
    (14,  'unova_towns', 'Opelucid City Mart',                  'Opelucid City Pokémon Center · Leftovers, Eviolite & Status Orbs',   'Unova Story',     'Opelucid City Mart'),
    (29,  'unova_towns', 'Humilau City Mart',                   'Humilau City Pokémon Center · Ice/Dragon Berries & Weather Rocks',   'Unova Story',     'Humilau City Mart'),
    (15,  'unova_towns', 'Victory Road Mart',                   'Unova Victory Road Pokémon Center · Specialty Poké Balls',           'Unova League',    'Victory Road Mart'),
    (16,  'unova_towns', 'Pokémon League Mart',                 'Pokémon League Lobby · Specialty Poké Balls',                        'Unova League',    'Pokémon League Mart'),
    (6,   'unova_towns', 'Accumula Town Mart',                  'Accumula Town Pokémon Center · Balls, Berries & Soothe Bell',        'Unova Postgame',  'Accumula Town Mart'),
    (7,   'unova_towns', 'Striaton City Mart',                  'Striaton City Pokémon Center · Setup & Stat-Boosting TMs',           'Unova Postgame',  'Striaton City Mart'),
    (8,   'unova_towns', 'Nacrene City Mart',                   'Nacrene City Pokémon Center · Mail stationery',                      'Unova Postgame',  'Nacrene City Mart'),
    (13,  'unova_towns', 'Icirrus City Mart',                   'Icirrus City Pokémon Center · Heavy-Duty Boots, Goggles & Power Herb', 'Unova Postgame',  'Icirrus City Mart'),
    (19,  'unova_towns', 'Black City / White Forest',           'Black City / White Forest Pokémon Center · Mail stationery',         'Unova Postgame',  'Black City / White Forest Mart'),
    # Unova Major Shopping Hubs (Driftveil Market, PWT Grounds, Shopping Mall Nine)
    (21,  'unova_hubs',  'Driftveil — Herb Shop',               'Driftveil City Market · Herbal Medicine & Berries',                     'Driftveil Hub',   'Driftveil Market'),
    (22,  'unova_hubs',  'Driftveil — Incense & Gear',          'Driftveil City Market · Breeding Incenses & Held Items',             'Driftveil Hub',   'Driftveil Market'),
    (86,  'unova_hubs',  'Driftveil — Evo Items',               'Driftveil City Market · All 42 Evolution Stones & Items (also Goldenrod 5F)', 'Driftveil Hub', 'Driftveil Market'),
    (96,  'unova_hubs',  'Driftveil — Kalos Megas',             'Driftveil City Market · Chesnaughtite, Delphoxite & Greninjite',       'Driftveil Hub',   'Driftveil Market'),
    (98,  'unova_hubs',  'Driftveil — Memories',                'Driftveil City Market · All 17 Type Memories for Silvally',            'Driftveil Hub',   'Driftveil Market'),
    (80,  'unova_hubs',  'PWT — Caps & Mints',                  'PWT Grounds · Reminder Girl (Ability Patch, Bottle Caps & 21 Mints)','PWT Grounds',     'PWT Grounds'),
    (101, 'unova_hubs',  'PWT — EV Doctor',                     'PWT Grounds · Discount Vitamins, EV Berries & Fresh Start Mochi',      'PWT Grounds',     'PWT Grounds'),
    (102, 'unova_hubs',  'PWT — Battle Gear',                   'PWT Grounds · Competitive Held Items & Berries',              'PWT Grounds',     'PWT Grounds'),
    (23,  'unova_hubs',  'Mall Nine 1F — Medicine',             'Route 9 Department Store · Potions, Status Heals & Repels',          'Mall Nine 1F',    'Shopping Mall Nine 1F'),
    (25,  'unova_hubs',  'Mall Nine 1F — Poké Balls',           'Route 9 Department Store · Standard & Specialty Poké Balls',  'Mall Nine 1F',    'Shopping Mall Nine 1F'),
    (20,  'unova_hubs',  'Mall Nine 2F — Battle Gear',          'Route 9 Dept. Store (also Nacrene City) · X-Items & Competitive Gear','Mall Nine 2F',   'Shopping Mall Nine 2F'),
    (26,  'unova_hubs',  'Mall Nine 2F — Vitamins',             'Route 9 Department Store · Vitamins, Wings & TMs',         'Mall Nine 2F',    'Shopping Mall Nine 2F'),
    (103, 'unova_hubs',  'Mall Nine 3F — Expanded TMs',         'Route 9 Department Store · Classic & Expanded TMs',   'Mall Nine 3F',    'Shopping Mall Nine 3F'),
    (88,  'unova_hubs',  'Mall Nine 3F — Mega Stones',          'Route 9 Department Store · Mega Stones Counter',                     'Mall Nine 3F',    'Shopping Mall Nine 3F'),
    (100, 'unova_hubs',  'Mall Nine 3F — G-Max Stones',         'Route 9 Dept. Store · Sonia (19 Gigantamax Mega Stones)',            'Mall Nine 3F',    'Shopping Mall Nine 3F'),
    # Johto Department Store, Underground & Town Shops
    (81,  'johto',       'Goldenrod 2F — Medicine',             'Goldenrod City Dept. Store · Potions, Revives & Status Heals',       'Goldenrod 2F',    'Goldenrod Dept. Store 2F'),
    (82,  'johto',       'Goldenrod 2F — Poké Balls',           'Goldenrod City Dept. Store · Poké Balls, Repels, Rope & Mail',       'Goldenrod 2F',    'Goldenrod Dept. Store 2F'),
    (83,  'johto',       'Goldenrod 3F — Battle Gear',          'Goldenrod City Dept. Store · X-Items, Held Items & Berries',   'Goldenrod 3F',    'Goldenrod Dept. Store 3F'),
    (84,  'johto',       'Goldenrod 4F — Vitamins',             'Goldenrod City Dept. Store (also Safari Zone Gate) · Stat Vitamins', 'Goldenrod 4F',    'Goldenrod Dept. Store 4F'),
    (85,  'johto',       'Goldenrod 5F — TMs',                  'Goldenrod City Dept. Store · 20 Classic & Utility TMs',              'Goldenrod 5F',    'Goldenrod Dept. Store 5F'),
    (86,  'johto',       'Goldenrod 5F — Evo Items',            'Goldenrod City Dept. Store · All 42 Evolution Stones & Items (also Driftveil)', 'Goldenrod 5F', 'Goldenrod Dept. Store 5F'),
    (87,  'johto',       'Goldenrod — Herb Shop',               'Goldenrod Tunnel · Herbal Medicine & Berries',                          'Goldenrod Tunnel','Goldenrod Underground'),
    (95,  'johto',       'Cherrygrove City Mart',               'Cherrygrove City PokéMart · Heal Ball & Greet Mail',                 'Johto Town',      'Cherrygrove City Mart'),
    (91,  'johto',       'Violet City Mart',                    'Violet City PokéMart · Heal Ball, Net Ball & Inquiry Mail',          'Johto Town',      'Violet City Mart'),
    (92,  'johto',       'Azalea Town Mart',                    'Azalea Town PokéMart · Apricorns & Specialty Balls',          'Johto Town',      'Azalea Town Mart'),
    (93,  'johto',       'Ecruteak City Mart',                  'Ecruteak City PokéMart · Heal Ball, Net Ball & Greet Mail',          'Johto Town',      'Ecruteak City Mart'),
    (94,  'johto',       'Olivine City Mart',                   'Olivine City PokéMart · Heal Ball, Net Ball & Like Mail',            'Johto Town',      'Olivine City Mart'),
    (89,  'johto',       'Mahogany Souvenir Shop',              'Mahogany Town · RageCandyBar & Travel Supplies',                     'Johto Town',      'Mahogany Souvenir Shop'),
    (90,  'johto',       'Blackthorn City Mart',                'Blackthorn City PokéMart · Net Ball, Dusk Ball & Greet Mail',        'Johto Town',      'Blackthorn City Mart'),
    (99,  'johto',       'Safari Zone Gate Mart',               'Johto Safari Zone Gate · Safari, Sport & Dream Balls',            'Johto Town',      'Safari Zone Gate Mart'),
    (97,  'johto',       'Indigo Plateau Mart',                 'Indigo Plateau Reception · Endgame Healing & Ultra Balls',           'Johto League',    'Indigo Plateau Mart'),
]


# First campaign opportunity for each Vol. II clerk. Directory 24 has no
# confirmed dispatch, so stock there cannot satisfy any acquisition check.
MART_SPLITS = {
    0: 0, 1: 1, 2: 3, 3: 5, 4: 7, 5: 8,
    6: 9, 7: 9, 9: 2, 10: 3, 11: 4, 12: 5, 13: 9, 14: 6, 17: 6, 18: 6,
    20: 7, 21: 4, 22: 4, 25: 7, 26: 7, 27: 0, 28: 1, 29: 7, 31: 5,
    82: 9, 83: 9, 84: 9, 87: 9, 92: 9, 99: 9, 102: 4, 103: 7,
}


def validate_shop_directory(marts):
    names = {mid: title for mid, _, title, *_ in ROM_MART_DIRECTORY}
    essential = {
        27: {'Pecha Berry', 'Cheri Berry'}, 1: {'TM12', 'TM39'},
        10: {'Wacan Berry'}, 12: {'Heavy-Duty Boots', 'Safety Goggles', 'Reaper Cloth'},
        103: {'TM158', 'TM177', 'TM189'},
    }
    seen = set()
    for mart in marts:
        mid = mart['mart_id']
        if mid in seen or mid not in names or mid not in MART_SPLITS:
            raise ValueError(f'Unknown or duplicate active mart {mid}')
        seen.add(mid)
        if mart.get('split') != MART_SPLITS[mid] or (mid > 5 and mart['location'] != names[mid]):
            raise ValueError(f'Mart {mid} must match {names[mid]} at split {MART_SPLITS[mid]}')

        stock = set(mart.get('replace_items', mart.get('add_items', [])))
        if missing := essential.get(mid, set()) - stock:
            raise ValueError(f'Mart {mid} missing advertised stock {sorted(missing)}')
    if missing := essential.keys() - seen:
        raise ValueError(f'Missing required counters {sorted(missing)}')
