#!/usr/bin/env python3
"""Audit every species' overworld temperament for Overworld Encounters.

Each species gets one of seven tiers centered on calm (3):

  0 timid       (-3) flees readily (sight 5; flees when lead >= wild - 5)
  1 shy         (-2) skittish (sight 4; flees when lead >= wild + 1)
  2 wary        (-1) cautious (sight 3; flees when lead >= wild + 5)
  3 calm        ( 0) placid / unbothered / static legendary: never chases or flees (unless repelled)
  4 territorial (+1) sight 3; chases if wild >= lead - 3, flees if lead >= wild + 12
  5 aggressive  (+2) sight 4; chases if wild >= lead - 7 (+ decaying base aggro), flees if lead >= wild + 20
  6 ferocious   (+3) sight 5; chases if wild >= lead - 15 (+ decaying base aggro), never flees (unless repelled)

`lead` and `wild` are matchup scores in wild-level units: real stats and best STAB
effectiveness after type-changing abilities (Water Absorb, Levitate, Scrappy ...), not raw
level (ow_threat_gap in shared/ow_interact.h).
(At runtime each spawned individual also gets a stable PID-derived personality offset.)

The tier comes from evidence, then hand-curated overrides:

  * Pokédex text from every game (research/snapshots/pokedex_entries_db.json): cue phrases for
    aggression (vicious, territorial, attacks, hunts ...), calmness/placidity (gentle,
    lazy, sleeps ...), and fear/skittishness (timid, cowardly, runs away, flees ...).
    Each unique entry counts once.
  * The ROM's abilities (Intimidate, Moxie, Strong Jaw ... vs Run Away, Wimp Out,
    Rattled vs Oblivious, Truant, Healer ...) and types (Dark, Fighting, Dragon vs Fairy).
  * Legendary, Mythical, Ultra Beast and Paradox species are always calm: they are
    static encounters, never roaming overworld spawns.
  * OVERRIDES below, each with a reason, for species whose reputation the text misses.

Outputs (both checked in, so building the ROM does not need this script):
  data/ow_temperament.json   per-species tier, score and reasons (reviewable)
  nds/include/ow_temperament.h       packed 4-bit table indexed by internal species id

Usage:
  .venv/bin/python3 tools/nds/ow_temperament.py [--rom roms/boundless_black2_vol1.nds]
  .venv/bin/python3 tools/nds/ow_temperament.py --check   # verify header matches JSON
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JSON_OUT = ROOT / 'data' / 'ow_temperament.json'
HEADER_OUT = ROOT / 'nds' / 'include' / 'ow_temperament.h'
DEX_DB = ROOT / 'research' / 'pokedex_entries_db.json'
TABLE_LEN = 1086  # internal species ids 0..1085

TIER_NAMES = ['timid', 'shy', 'wary', 'calm', 'territorial', 'aggressive', 'ferocious']
CALM_IDX = 3

# ---------------------------------------------------------------------------
# Pokédex text cues. (pattern, weight). Patterns are matched case-insensitively
# against each unique entry; an entry contributes the max positive and the min
# negative weight it matches, so long entries are not over-counted.
# ---------------------------------------------------------------------------
AGGRO_CUES = [
    (r'\bvicious', 3), (r'\bferocious', 3), (r'\bsavage', 3), (r'\bviolent', 3), (r'\bbrutal', 3),
    (r'\bbloodthirsty', 3), (r'\bmerciless', 3), (r'\bruthless', 3), (r'\bmaliciou', 2),
    (r'\baggressive', 3), (r'\bbelligerent', 3), (r'\bhostile', 2), (r'\bfierce', 2),
    (r'short[- ]tempered', 3), (r'quick[- ]tempered', 3), (r'hot[- ]tempered', 3),
    (r'bad[- ]tempered', 3), (r'ill[- ]tempered', 3), (r'\btemper\b', 2), (r'\benraged?\b', 2),
    (r'\brage\b', 2), (r'\bangry\b', 2), (r'\bangers?\b', 1), (r'\bfury\b', 2), (r'\bfurious', 2),
    (r'\brampag', 3), (r'\bterritor', 2), (r'\bintruder', 2), (r'\binvaders?\b', 2),
    (r'attacks? (?:anything|anyone|everything|people|humans|whatever)', 3),
    (r'\bwill attack\b', 2), (r'\battacks? (?:in|without)', 2), (r'\bpicks? fights?', 3),
    (r'\bpounces?\b', 2), (r'\bambush', 2), (r'\bswoops? down', 2), (r'\bcharges? (?:at|into|headlong)', 2),
    (r'(?<!from )(?<!avoid )(?<!escape )(?<!its )(?<!their )\bpredator\b(?!s)', 2), (r'\bpreys? (?:on|upon)', 2),
    (r'\bhunts? (?:for |down |its |prey|in packs)', 2), (r'\bhunting (?:prey|for)', 2),
    (r'\bdevours?', 2), (r'\bmaul', 2), (r'\bgores?\b', 2), (r'\bchomps?\b', 1),
    (r'\bdangerous (?:pokémon|to approach|if)', 2), (r'\bfearsome', 2),
    (r'\bbattle[- ]hungry', 3), (r'\bloves? (?:to )?(?:battle|fight)', 3), (r'\bpugnacious', 3),
    (r'\bcombative', 3), (r'\bwarlike', 3), (r'\bthrashes?', 2), (r'\bstings?\b', 1),
    (r'\bmobs?\b', 1), (r'\bswarms? (?:and|to|over)', 1), (r'\bgangs? up', 2), (r'\bbully', 2), (r'\bunruly', 2),
    (r'\bprovoke', 1), (r'\bpossessive', 1), (r'\bdestructive', 2), (r'\bdon.t (?:approach|get close)', 2),
]
CALM_CUES = [
    (r'\btimid', -3), (r'\bgentle', -3), (r'\bdocile', -3), (r'\bshy\b', -3), (r'\bcowardly', -3),
    (r'\bcalm\b', -2), (r'\bmeek', -3), (r'\bpassive', -2), (r'\bpeace', -2), (r'\bharmless', -3),
    (r'\bfriendly', -3), (r'\bkind\b', -2), (r'\bkindly', -2), (r'\bcaring', -2), (r'\bnurtur', -2),
    (r'\baffection', -2), (r'\bplayful', -1), (r'\binnocent', -2), (r'\bnaive', -2),
    (r'\bcarefree', -2), (r'\beasygoing', -2), (r'\bmellow', -2), (r'\blazy', -2), (r'\bsluggish', -2),
    (r'\bsleeps? (?:all|most|for|through)', -2), (r'\bdozes?', -2), (r'\bnaps?\b', -1), (r'\bdaydream', -2),
    (r'runs? away', -2), (r'\bflees?\b', -2), (r'\bhides? (?:from|when|if)', -2),
    (r'\bwary\b', -1), (r'\bskittish', -3), (r'\bnervous', -2), (r'\bscared', -2),
    (r'\bfrightened', -2), (r'\bheals? (?:the |people|others|wound|injur)', -2), (r'\bhealing (?:power|abilit)', -2),
    (r'\bsoothes?', -2), (r'\bcomforts?', -2), (r'\bhappiness\b', -2), (r'\bgood luck', -1),
    (r'\bloyal', -1), (r'\bobedient', -2), (r'\bpolite', -2), (r'\bfond of people', -3),
    (r'\bloves? people', -3), (r'\bhelps? (?:people|lost|those)', -3), (r'\bdislikes? (?:battle|fight)', -3),
    (r'\bhates? (?:battle|fight)', -3), (r'\brarely (?:battle|fight|attack)', -2),
    (r'\bnever (?:battle|fight|attack)', -3), (r'\bdoes not (?:battle|fight|attack)', -2),
    (r'\bavoids? (?:battle|fight|conflict)', -3), (r'\bdrifts? (?:along|about|on)', -1),
]

# Abilities (ROM names, case-insensitive) that signal temperament.
AGGRO_ABILITIES = {
    'intimidate': 2, 'moxie': 2, 'strong jaw': 2, 'tough claws': 1, 'anger point': 2, 'rivalry': 1,
    'defiant': 1, 'guts': 1, 'hustle': 1, 'reckless': 1, 'sheer force': 1, 'iron fist': 1,
    'mold breaker': 1, 'pressure': 1, 'sharpness': 1, 'super luck': 1, 'sniper': 1,
    'beast boost': 1, 'speed boost': 1, 'pickpocket': 1, 'anger shell': 2, 'stench': 0,
    'competitive': 1, 'stakeout': 2, 'merciless': 2, 'scrappy': 1, 'unnerve': 1,
    'poison touch': 1, 'rough skin': 1, 'iron barbs': 0, 'berserk': 2, 'protean': 0,
}
CALM_ABILITIES = {
    'run away': -2, 'pickup': -1, 'cute charm': -2, 'friend guard': -2, 'healer': -2,
    'natural cure': -1, 'klutz': -1, 'oblivious': -2, 'own tempo': -2, 'serene grace': -2,
    'sweet veil': -2, 'pastel veil': -2, 'simple': -1, 'unaware': -1, 'truant': -2,
    'slow start': -2, 'honey gather': -2, 'flower veil': -2, 'aroma veil': -2, 'well-baked body': -1,
    'symbiosis': -2, 'misty surge': -1, 'regenerator': -1, 'shed skin': 0, 'levitate': -1,
    'early bird': -1, 'comatose': -2, 'curious medicine': -2, 'hospitality': -2, 'gluttony': -1,
    'cheek pouch': -1, 'fluffy': -1, 'shield dust': -1, 'leaf guard': -1, 'harvest': -1,
}
FEAR_CUES = [
    (r'\btimid', 3), (r'\bcowardly', 3), (r'\bskittish', 3), (r'\bfearful', 3),
    (r'\bteleports? away', 3), (r'\bfrightened', 2), (r'\bscared', 2), (r'\bnervous', 2),
    (r'\bshy\b', 2), (r'\bstartled', 2), (r'\bpanics?\b', 2), (r'\bafraid', 2), (r'\bmeek', 2),
    (r'(?<!foes )(?<!foe )(?<!enemies )(?<!opponents )(?<!predators )\bruns? away', 3),
    (r'(?<!foes )(?<!foe )(?<!enemies )(?<!opponents )(?<!predators )\bflees?\b', 3),
    (r'\bhides? (?:from|when|if|in|under|behind|away)', 2),
    (r'\bescapes? (?:from|at|by)', 2), (r'\bwary\b', 1), (r'\bcautious', 1),
]
PLACID_CUES = [
    (r'\blazy', 3), (r'\bsluggish', 3), (r'\bsleeps? (?:all|most|for|through)', 3),
    (r'\bdozes?', 2), (r'\bnaps?\b', 2), (r'\bobedient', 2), (r'\bfond of people', 3),
    (r'\bloves? people', 3), (r'\bhelps? (?:people|lost|those)', 3), (r'\bheals? (?:the |people|others)', 2),
    (r'\bcalm\b', 2), (r'\bcarefree', 2), (r'\beasygoing', 2), (r'\bmellow', 2),
    (r'\bdim[- ]witted', 3), (r'\boblivious', 3), (r'\bimmobile', 3), (r'\bhardens? its shell', 3),
]
FEAR_ABILITIES = {
    'run away': 3, 'wimp out': 4, 'rattled': 3, 'emergency exit': 2, 'anticipation': 1,
}
PLACID_ABILITIES = {
    'oblivious': 3, 'truant': 3, 'slow start': 3, 'comatose': 3, 'unaware': 2,
    'healer': 2, 'hospitality': 2, 'own tempo': 2, 'simple': 1, 'regenerator': 1,
}

TYPE_NAMES = ['Normal', 'Fighting', 'Flying', 'Poison', 'Ground', 'Rock', 'Bug', 'Ghost', 'Steel',
              'Fire', 'Water', 'Grass', 'Electric', 'Psychic', 'Ice', 'Dragon', 'Dark', 'Fairy']
TYPE_WEIGHT = {'Fighting': 2, 'Dark': 2, 'Dragon': 1, 'Fairy': -2, 'Psychic': -1}

# Legendary, Mythical, Ultra Beast, Paradox (National Dex numbers): static encounters only.
SPECIAL = set(
    [144, 145, 146, 150, 151, 243, 244, 245, 249, 250, 251, 377, 378, 379, 380, 381, 382, 383, 384,
     385, 386, 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494]
    + list(range(638, 650)) + list(range(716, 722)) + [772, 773] + list(range(785, 810))
    + list(range(888, 899)) + list(range(984, 996)) + list(range(1001, 1011)) + list(range(1014, 1026))
)

# ---------------------------------------------------------------------------
# Curated overrides: National Dex number -> (tier, reason). These win over the
# evidence score. Kept to species whose reputation is well established in the
# games (Pokédex, anime/game behaviour) but under- or over-stated by keyword cues.
# ---------------------------------------------------------------------------
OVERRIDES: dict[int, tuple[int, str]] = {}


def _o(tier: int, reason: str, *dex: int) -> None:
    for d in dex:
        OVERRIDES[d] = (tier, reason)


# Ferocious: notorious attackers and apex predators.
_o(3, 'Swarms and stings anything that nears its nest', 15)                        # Beedrill
_o(3, 'Pecks and flies at people relentlessly; flock hunter', 21, 22)             # Spearow, Fearow
_o(3, 'Flies into a rage at the slightest provocation', 56, 57, 979)               # Mankey line + Annihilape
_o(3, 'Brutally vicious and destructive', 130)                                     # Gyarados
_o(3, 'Charges anything once its tail-whipping fury is up', 128)                   # Tauros
_o(3, 'Gangs up and shreds prey; "bully of the sea"', 318, 319)                    # Carvanha, Sharpedo
_o(3, 'Hunts in packs and chases down prey', 261, 262)                             # Poochyena, Mightyena
_o(3, 'Pack hunter whose howl precedes an attack', 228, 229)                       # Houndour, Houndoom
_o(3, 'Lives for battle with its sworn rival', 335, 336)                           # Zangoose, Seviper
_o(3, 'Hunts with lethal speed; prized as a predator', 215, 461, 903)              # Sneasel, Weavile, Sneasler
_o(3, 'Mountain-shaking tyrant that seeks out opponents', 246, 247, 248)           # Larvitar line
_o(3, 'Land shark that ambushes prey', 443, 444, 445)                              # Gible line
_o(3, 'Rampages, devouring everything in its path', 633, 634, 635)                 # Deino line
_o(3, 'Swims in schools that attack anything', 550)                                # Basculin
_o(3, 'Leads a pack that attacks anything entering its territory', 624, 625, 983)  # Pawniard line
_o(3, 'Charges headlong and never backs down', 626)                                # Bouffalant
_o(3, 'Ambush predator that drags prey underground', 551, 552, 553)                # Sandile line
_o(3, 'Explosive temper; attacks without warning', 696, 697)                       # Tyrunt, Tyrantrum
_o(3, 'Pursues prey with a venomous bite', 23, 24)                                 # Ekans, Arbok
_o(3, 'Fiercely protective hunters that wrestle prey down', 217, 901)              # Ursaring, Ursaluna
_o(3, 'Smashes anything with its hammer', 957, 958, 959)                           # Tinkatink line
_o(3, 'Chases prey across the plains for days', 744, 745)                          # Rockruff, Lycanroc
_o(3, 'Swoops from the sky to snatch prey', 627, 628, 629, 630, 661, 662, 663)     # Rufflet/Vullaby/Fletchling lines
_o(3, 'Unpredictable dragon that attacks with its tail', 621)                      # Druddigon
_o(3, 'Venomous hunter that crushes prey in its pincers', 451, 452)                # Skorupi, Drapion
_o(3, 'Clamps down on prey and will not let go', 833, 834)                         # Chewtle, Drednaw
_o(3, 'Gnaws through anything in its path as a swarm', 632)                        # Durant
_o(3, 'Clouds of electric spiders that attack intruders', 595, 596)                # Joltik, Galvantula
_o(3, 'Poisonous centipede that bites when approached', 543, 544, 545)             # Venipede line

# Aggressive: territorial fighters and opportunistic hunters.
_o(2, 'Loves to battle and trains constantly', 66, 67, 68, 106, 107, 236, 237, 296, 297,
   307, 308, 532, 533, 534, 538, 539, 619, 620, 701, 739, 740, 759, 760)
_o(2, 'Picks fights and kicks sand at foes', 559, 560)                             # Scraggy, Scrafty
_o(2, 'Proud fighter that rarely backs down', 447, 448)                            # Riolu, Lucario
_o(2, 'Snaps at anything that strays near', 98, 99, 341, 342, 736)                 # Krabby/Corphish/Crabrawler
_o(2, 'Intimidating guard dog that barks at strangers', 58, 59, 209, 210, 506, 507, 508)
_o(2, 'Cunning thief that ambushes travelers', 509, 510, 827, 828)                 # Purrloin, Nickit lines
_o(2, 'Hostile crow that mobs trespassers', 198, 430, 821, 822, 823)               # Murkrow line, Rookidee line
_o(2, 'Strong, territorial bug that drives off intruders', 123, 127, 212, 214, 900)
_o(2, 'Fearless dragon that sharpens its tusks in combat', 610, 611, 612)          # Axew line
_o(2, 'Territorial sea predator', 72, 73, 690, 691)                                # Tentacool, Skrelp lines
_o(2, 'Electric shock hunters of the plains', 403, 404, 405)                       # Shinx line
_o(2, 'Snaps at prey from the riverbed', 158, 159, 160)                            # Totodile line
_o(2, 'Prey on fishermen and swimmers', 211, 904)                                  # Qwilfish, Overqwil
_o(2, 'Fiery-tempered fighters', 240, 126, 467, 125, 466, 239)                     # Magby/Magmar/Elekid lines
_o(2, 'Rams anything with its horn', 111, 112, 464)                                # Rhyhorn line
_o(2, 'Easily angered; sets things ablaze', 554, 555)                              # Darumaka, Darmanitan
_o(2, 'Poisonous frog that jabs with its claws', 453, 454)                         # Croagunk, Toxicroak
_o(2, 'Glides down silently to strike', 207, 472)                                  # Gligar, Gliscor
_o(2, 'Pincer-wielding hunters', 616, 617, 588, 589)                               # Karrablast line etc.
_o(2, 'Proud lion that defends its pride', 667, 668)                               # Litleo, Pyroar
_o(2, 'Hunts from the dark with spider silk', 167, 168, 917, 918)                  # Spinarak, Tarountula lines
_o(2, 'Notorious pranksters that attack travelers', 859, 860, 861)                 # Impidimp line
_o(2, 'Big, rough and quick to fight', 674, 675)                                   # Pancham, Pangoro
_o(2, 'Attacks with venom from its spines', 747, 748)                              # Mareanie, Toxapex
_o(2, 'Kicks with great force when it feels threatened', 919, 920)                 # Nymble, Lokix
_o(2, 'Loyal but menacing guard dog', 942, 943)                                    # Maschiff, Mabosstiff
_o(2, 'Strikes from the sky at anything it sees', 962)                             # Bombirdier
_o(2, 'Chomps on prey with its jaws', 950)                                         # Klawf
_o(2, 'Dangerous fighting cattle and horses', 749, 750)                            # Mudbray, Mudsdale
_o(2, 'Its "hug" can break bones; very dangerous', 759, 760)                       # Stufful, Bewear
_o(2, 'Ice dragon that ambushes prey', 996, 997, 998)                              # Frigibax line
_o(2, 'Sharp-tempered axe mantis', 900)                                            # Kleavor
_o(2, 'Spits fire at those who disturb it', 850, 851)                              # Sizzlipede, Centiskorch
_o(2, 'Ambushes from the shadows', 302)                                            # Sableye

# Territorial: will defend its patch but is not looking for trouble.
_o(1, 'Pecks at those who come near its nest', 16, 17, 18, 519, 520, 521, 276, 277, 396, 397, 398, 731)
_o(1, 'Bites when cornered or disturbed', 19, 20, 161, 162, 263, 264, 399, 400, 504, 505, 819, 820)
_o(1, 'Mildly territorial rodent', 29, 30, 31, 32, 33, 34)                         # Nidoran lines
_o(1, 'Guards its burrow', 27, 28, 50, 51, 194, 195)

# Calm: harmless, gentle or famously docile species.
_o(0, 'Gentle and caring; heals others', 113, 242, 440, 531, 594, 764, 856, 857, 858)
_o(0, 'Famously slow and dim-witted', 79, 80, 199, 194, 195, 422, 423)
_o(0, 'Only cares about eating and sleeping', 143, 446)                            # Snorlax, Munchlax
_o(0, 'Gentle herbivore', 1, 2, 3, 152, 153, 154, 387, 388, 389, 495, 496, 497)
_o(0, 'Shy and timid; flees from people', 25, 172, 26, 133, 175, 176, 468, 173, 35, 36, 39, 40, 174)
_o(0, 'Harmless floating Pokémon', 92, 200, 425, 426, 353, 354, 355, 356, 477, 562, 563, 592, 593)
_o(0, 'Drifting plant and spore Pokémon', 43, 44, 45, 182, 69, 70, 71, 187, 188, 189, 270, 271, 272)
_o(0, 'Docile cocoon / larva', 10, 11, 13, 14, 265, 266, 268, 412, 540, 541, 664, 665)
_o(0, 'Placid water Pokémon', 60, 61, 186, 118, 119, 129, 170, 171, 183, 184, 298, 349, 350, 370)
_o(0, 'Friendly companion to people', 37, 38, 52, 133, 134, 135, 136, 196, 197, 470, 471, 700)


# ---------------------------------------------------------------------------
# Full review of every wild-spawnable species the evidence score would otherwise
# place on its own (and corrections to the broad groups above). Applied last.
# ---------------------------------------------------------------------------
WILD_AUDIT: dict[int, dict[str, list[int]]] = {
    3: {
        'Apex predator that hunts anything it sees': [34, 142, 373, 628, 630, 663, 715, 847],
        'Territorial tyrant; attacks anything on its mountain': [306],
    },
    2: {
        'Hunts prey and attacks people who stray close': [42, 53, 105, 141, 328, 332, 348, 367, 455, 631, 687],
        'Lures prey, then strikes': [71, 303, 563, 593, 770, 781],
        'Ghost that stalks travelers': [94, 97, 355, 478, 608, 609, 679, 680],
        'Charges headlong when angered': [232, 323, 371, 450, 473, 523],
        'Territorial fighter that defends its range fiercely': [227, 305, 340, 408, 409, 558, 766, 768, 853, 870],
        'Strikes with claws, fists or kicks at intruders': [254, 256, 286, 288, 416, 475, 614, 689, 763, 865, 937],
        'Feisty and quick to pick a fight': [6, 20, 33, 267, 277, 398, 469, 604, 627, 662, 734, 735, 758],
        'Dragon that seeks out strong opponents': [783, 784, 882, 887],
        'Ill-tempered and dangerous to approach': [849, 858, 862, 902, 931, 944, 952, 966, 973],
    },
    1: {
        'Defends its nest or patch when approached': [17, 18, 28, 31, 52, 70, 115, 117, 119, 230, 264, 276, 308,
                                                      365, 396, 397, 505, 520, 521, 752, 820, 857, 975, 977],
        'Bites or stings when disturbed': [19, 41, 47, 91, 100, 101, 169, 204, 205, 434, 435, 618, 757],
        'Wary watcher that drives intruders off': [62, 74, 75, 76, 95, 157, 208, 524, 525, 526, 529, 530],
        'Hunts small prey; may give chase': [139, 193, 537, 164, 223, 224, 331, 346, 362, 368, 591, 603, 615, 711, 846, 941,
                                             961, 976],
        'Mischievous or cursed; lashes out at the curious': [92, 93, 354, 356, 425, 426, 442, 477, 592, 607, 709,
                                                              769, 778, 864, 867],
        'Proud or prickly; stands its ground': [78, 83, 85, 96, 203, 221, 234, 235, 252, 275, 284, 291, 295, 304,
                                                 309, 310, 329, 330, 372, 375, 376, 391, 407, 432, 512, 561, 565,
                                                 566, 567, 571, 584, 598, 601, 623, 629, 637, 658, 661, 681, 688,
                                                 693, 714, 724, 738, 754, 776, 779, 782, 812, 836, 841, 843, 844,
                                                 852, 877, 880, 886, 923, 947, 956, 965, 970],
    },
    0: {
        'Docile or shy; avoids people': [1, 2, 3, 4, 7, 12, 16, 27, 29, 30, 46, 48, 49, 50, 51, 54, 55, 63, 64,
                                         65, 77, 81, 82, 84, 86, 87, 88, 89, 102, 103, 104, 108, 109, 110, 114,
                                         116, 120, 121, 122, 124, 131, 132, 137, 138, 140, 147, 148, 149, 155,
                                         161, 162, 163, 165, 166, 177, 178, 179, 181, 185, 190, 191, 192, 200,
                                         201, 202, 206, 213, 216, 218, 219, 220, 222, 225, 226, 231, 233, 238,
                                         241, 255, 258, 260, 263, 269, 273, 278, 279, 280, 281, 282, 283, 285,
                                         287, 289, 290, 293, 299, 300, 301, 307, 311, 312, 313, 314, 315, 316,
                                         317, 320, 321, 322, 324, 325, 326, 327, 333, 334, 337, 338, 339, 343,
                                         344, 351, 352, 353, 357, 358, 359, 360, 363, 364, 366, 369, 374, 390,
                                         393, 399, 400, 401, 402, 406, 410, 411, 414, 415, 417, 418, 419, 420,
                                         421, 424, 427, 428, 429, 431, 433, 436, 437, 438, 439, 441, 449, 457,
                                         458, 460, 462, 463, 465, 474, 476, 479, 498, 501, 504, 511, 513, 514,
                                         515, 516, 517, 518, 519, 522, 527, 528, 535, 536, 542, 546, 547, 548,
                                         549, 556, 557, 562, 564, 568, 569, 570, 572, 573, 574, 575, 576, 577,
                                         578, 579, 580, 581, 582, 585, 586, 587, 590, 597, 599, 600, 602, 605,
                                         606, 622, 636, 650, 653, 655, 656, 659, 660, 666, 669, 671, 672, 673,
                                         676, 677, 678, 682, 684, 686, 694, 695, 698, 699, 702, 703, 704, 705,
                                         706, 707, 708, 710, 712, 713, 722, 725, 728, 730, 731, 733, 737, 741,
                                         742, 743, 746, 751, 753, 755, 756, 761, 762, 765, 767, 771, 774, 775,
                                         777, 780, 810, 813, 816, 819, 824, 826, 829, 830, 831, 832, 835, 837,
                                         838, 839, 840, 842, 845, 848, 854, 855, 856, 866, 868, 871, 872, 873,
                                         874, 875, 876, 878, 879, 881, 883, 884, 885, 899, 906, 909, 911, 912,
                                         915, 916, 921, 924, 925, 926, 927, 928, 930, 932, 933, 934, 935, 936,
                                         938, 939, 940, 946, 948, 949, 951, 953, 954, 955, 960, 963, 964, 967,
                                         968, 969, 971, 972, 974, 978, 980, 981, 982, 999, 1000, 1012],
        'Lazy, slow or sleepy': [79, 80, 143, 199, 446],
    },
}


# Evolution-stage ramp, applied after WILD_AUDIT: young forms are bolder in proportion to
# their size, so lines escalate (e.g. Axew territorial -> Fraxure aggressive -> Haxorus
# ferocious) instead of every stage inheriting the final form's temperament.
STAGE_AUDIT: dict[int, dict[str, list[int]]] = {
    3: {
        'Fully grown apex of a ferocious line': [24, 160, 229, 248, 262, 445, 444, 553, 552, 545, 612, 625,
                                                  635, 634, 745, 834, 959],
    },
    2: {
        'Growing member of a ferocious line; already dangerous': [23, 159, 228, 246, 247, 261, 443, 551, 543,
                                                                   544, 611, 624, 633, 744, 833, 958, 596, 621,
                                                                   626, 451, 696],
        'Grown fighter of its line': [448, 73, 99, 168, 198, 405, 404, 430, 454, 507, 510, 534, 533, 555, 589,
                                      620, 668, 675, 748, 860, 861, 943, 920, 210, 950],
    },
    1: {
        'Young or small; bold but easily outmatched': [58, 59, 66, 72, 98, 125, 126, 167, 209, 236, 239, 240,
                                                        403, 447, 453, 506, 508, 509, 532, 554, 588, 595,
                                                        610, 617, 619, 667, 674, 747, 749, 759, 827, 828, 859,
                                                        917, 918, 919, 942, 957, 996, 850, 158],
    },
    0: {
        'Small larva or shell; harmless': [736, 616],
    },
}


# Curated fear/placidity tiers applied to species classified as non-aggressive (calm):
#   -3 timid, -2 shy, -1 wary, 0 calm (explicitly unbothered / placid / lazy / cocoon).
FEAR_AUDIT: dict[int, dict[str, list[int]]] = {
    -3: {
        'Famously flighty or cowardly; bolts on sight': [
            63, 165, 172, 173, 174, 175, 191, 206, 280, 293, 298, 300, 349, 360,
            433, 438, 440, 570, 664, 677, 742, 746, 767, 816, 829, 840, 848, 856,
            868, 872, 924, 960, 999,
        ],
    },
    -2: {
        'Skittish or shy; flees from stronger trainers': [
            10, 13, 25, 35, 36, 39, 43, 48, 77, 84, 133, 155, 161, 176, 187, 216,
            231, 265, 290, 311, 312, 333, 401, 406, 415, 417, 420, 427, 458, 504,
            531, 546, 548, 572, 585, 587, 659, 669, 678, 702, 704, 731, 743, 753,
            755, 761, 764, 831, 832, 921, 928, 951, 955, 982,
        ],
    },
    -1: {
        'Cautious wild critter; flees when clearly outleveled': [
            16, 27, 29, 30, 37, 46, 50, 54, 60, 69, 102, 116, 118, 120, 162, 163,
            170, 177, 179, 183, 188, 190, 220, 222, 225, 255, 258, 263, 270, 273,
            278, 283, 285, 313, 314, 315, 325, 327, 352, 361, 363, 366, 370, 399,
            418, 422, 428, 431, 449, 456, 519, 522, 527, 535, 540, 542, 556, 573,
            574, 580, 582, 586, 590, 613, 616, 660, 672, 682, 684, 686, 694, 705,
            736, 751, 777, 819, 824, 835, 845, 915, 925, 926, 938, 940, 963,
        ],
    },
    0: {
        'Placid, lazy, sleepy or immobile; never flees': [
            11, 14, 79, 80, 81, 82, 108, 113, 129, 131, 132, 137, 143, 149, 185,
            194, 195, 199, 201, 202, 213, 233, 241, 242, 266, 268, 287, 289, 299,
            320, 321, 322, 324, 337, 338, 343, 344, 412, 423, 436, 437, 446, 462,
            463, 474, 476, 517, 518, 541, 564, 568, 569, 577, 578, 579, 594, 599,
            600, 615, 622, 665, 706, 707, 712, 713, 765, 771, 775, 780, 837, 838,
            839, 871, 874, 875, 876, 884, 980,
        ],
    },
}

FEAR_OVERRIDES: dict[int, tuple[int, str]] = {}


def _apply_wild_audit() -> None:
    for tier, groups in [*WILD_AUDIT.items(), *STAGE_AUDIT.items()]:
        for reason, dexes in groups.items():
            for d in dexes:
                OVERRIDES[d] = (tier, reason)
    for ftier, groups in FEAR_AUDIT.items():
        for reason, dexes in groups.items():
            for d in dexes:
                FEAR_OVERRIDES[d] = (ftier, reason)


_apply_wild_audit()


def norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', s.lower())


def text_score(texts: list[str], name: str = '') -> tuple[float, list[str], list[str]]:
    """Per-entry max/min cue weights, averaged over unique entries."""
    total = 0.0
    own = re.compile(re.escape(name.lower()) + r"\w*") if name else None
    hit_pos: dict[str, int] = {}
    hit_neg: dict[str, int] = {}
    for t in texts:
        lt = t.lower()
        if own:
            lt = own.sub(' ', lt)
        pos = 0
        neg = 0
        for pat, w in AGGRO_CUES:
            m = re.search(pat, lt)
            if m:
                pos = max(pos, w)
                hit_pos[m.group(0)] = hit_pos.get(m.group(0), 0) + 1
        for pat, w in CALM_CUES:
            m = re.search(pat, lt)
            if m:
                neg = min(neg, w)
                hit_neg[m.group(0)] = hit_neg.get(m.group(0), 0) + 1
        total += pos + neg
    n = max(1, len(texts))
    top = lambda d: [k for k, _ in sorted(d.items(), key=lambda kv: -kv[1])[:4]]
    return total / n * 3.0, top(hit_pos), top(hit_neg)


def fear_text_score(texts: list[str], name: str = '') -> tuple[float, list[str]]:
    """Net fear vs placidity score from Pokédex entries for non-aggressive species."""
    total = 0.0
    own = re.compile(re.escape(name.lower()) + r"\w*") if name else None
    hits: dict[str, int] = {}
    for t in texts:
        lt = t.lower()
        if own:
            lt = own.sub(' ', lt)
        fear = 0
        placid = 0
        for pat, w in FEAR_CUES:
            m = re.search(pat, lt)
            if m:
                fear = max(fear, w)
                hits[m.group(0)] = hits.get(m.group(0), 0) + 1
        for pat, w in PLACID_CUES:
            if re.search(pat, lt):
                placid = max(placid, w)
        total += fear - placid
    n = max(1, len(texts))
    top = [k for k, _ in sorted(hits.items(), key=lambda kv: -kv[1])[:4]]
    return total / n * 4.0, top


def classify_fear(score: float) -> int:
    """Return signed tier in {-3, -2, -1, 0} for a non-aggressive species."""
    if score >= 4.0:
        return -3
    if score >= 2.0:
        return -2
    if score >= 0.6:
        return -1
    return 0


def classify(score: float) -> int:
    if score >= 4.0:
        return 3
    if score >= 2.0:
        return 2
    if score >= 0.6:
        return 1
    return 0


def pack(tiers: list[int]) -> bytes:
    out = bytearray((len(tiers) + 1) // 2)
    for i, t in enumerate(tiers):
        out[i >> 1] |= (t & 0xF) << ((i & 1) * 4)
    return bytes(out)


def render_header(tiers: list[int]) -> str:
    data = pack(tiers)
    lines = []
    for i in range(0, len(data), 16):
        lines.append('    ' + ' '.join(f'0x{b:02X},' for b in data[i:i + 16]))
    return (
        '// Generated by tools/nds/ow_temperament.py from data/ow_temperament.json. Do not edit.\n'
        '// Overworld temperament per internal species id, 4 bits each (little-endian within a byte):\n'
        '//   0 timid, 1 shy, 2 wary, 3 calm, 4 territorial, 5 aggressive, 6 ferocious.\n'
        '#ifndef OW_TEMPERAMENT_H\n#define OW_TEMPERAMENT_H\n\n#include <stdint.h>\n\n'
        f'#define OW_TEMPERAMENT_COUNT {len(tiers)}u\n'
        '#define OW_TEMP_TIMID       0u\n'
        '#define OW_TEMP_SHY         1u\n'
        '#define OW_TEMP_WARY        2u\n'
        '#define OW_TEMP_CALM        3u\n'
        '#define OW_TEMP_TERRITORIAL 4u\n'
        '#define OW_TEMP_AGGRESSIVE  5u\n'
        '#define OW_TEMP_FEROCIOUS   6u\n\n'
        'static const uint8_t s_ow_temperament[] = {\n' + '\n'.join(lines) + '\n};\n\n'
        'static inline uint32_t ow_species_temperament(uint32_t species) {\n'
        '    if (species >= OW_TEMPERAMENT_COUNT) return OW_TEMP_CALM;\n'
        '    return (s_ow_temperament[species >> 1] >> ((species & 1u) * 4u)) & 0xFu;\n'
        '}\n\n#endif\n'
    )


def write_header(tiers: list[int]) -> None:
    HEADER_OUT.write_text(render_header(tiers), encoding='utf-8')


def tiers_from_json() -> list[int]:
    doc = json.loads(JSON_OUT.read_text(encoding='utf-8'))
    tiers = [CALM_IDX] * TABLE_LEN
    for row in doc['species']:
        tiers[row['sid']] = TIER_NAMES.index(row['tier'])
    return tiers


OW_METHODS = {'grass': (0x08, 12), 'dark_grass': (0x38, 12), 'shimmering_grass': (0x68, 12),
              'surf': (0x98, 5), 'rippling_surf': (0xAC, 5)}


def wild_species(rom, lut) -> set[int]:
    """Species that can spawn as overworld encounters (grass/surf tables) in Layer 1 or Vol. II."""
    import struct
    import ndspy.narc
    out: set[int] = set()
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    for raw in n127.files:
        for season in range(len(raw) // 232):
            for off, cnt in OW_METHODS.values():
                for k in range(cnt):
                    sp = struct.unpack_from('<H', raw, season * 232 + off + k * 4)[0] & 0x7FF
                    if sp:
                        out.add(sp)
    vol2 = ROOT / 'data' / 'unwritten' / 'base' / 'encounters.json'
    for loc in json.loads(vol2.read_text(encoding='utf-8'))['locations']:
        for method, slots in loc.get('methods', {}).items():
            if method in OW_METHODS:
                for slot in slots:
                    try:
                        out.add(lut.rom_species(slot['species']))
                    except (KeyError, AttributeError):
                        pass
    return out


def audit(rom_path: Path) -> dict:
    sys.path[:0] = [str(ROOT)]
    import ndspy.narc
    import ndspy.rom
    from base_lib import BB2Lookup, read_personal

    from tools.species_ids import SpeciesIds

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    lut = BB2Lookup(rom)
    species_ids = SpeciesIds.load()
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    dex = json.loads(DEX_DB.read_text(encoding='utf-8'))['species']
    ability_names = [norm(a) for a in lut.ability_names]
    aggro_ab = {norm(k): v for k, v in AGGRO_ABILITIES.items()}
    calm_ab = {norm(k): v for k, v in CALM_ABILITIES.items()}
    fear_ab = {norm(k): v for k, v in FEAR_ABILITIES.items()}
    placid_ab = {norm(k): v for k, v in PLACID_ABILITIES.items()}

    wild = wild_species(rom, lut)

    rows = []
    for rom_species in species_ids:
        national_dex = species_ids.to_national_dex(rom_species)
        info = dex.get(str(national_dex), {})
        name = info.get('species_name') or lut.species_names[rom_species]
        texts = sorted({e['text'] for e in info.get('entries', []) if e.get('text')})
        tscore, pos_hits, neg_hits = text_score(texts, name)
        ftscore, fear_hits = fear_text_score(texts, name)

        p = read_personal(bytes(n016.files[rom_species]))
        abil = []
        ascore = 0
        fascore = 0
        for key in ('ability1', 'ability2', 'ability_hidden'):
            a = p[key]
            if 0 < a < len(ability_names) and lut.ability_names[a] not in abil:
                abil.append(lut.ability_names[a])
                an = ability_names[a]
                ascore += aggro_ab.get(an, 0) + calm_ab.get(an, 0)
                fascore += fear_ab.get(an, 0) - placid_ab.get(an, 0)
        types = sorted({TYPE_NAMES[t] for t in (p['type1'], p['type2']) if t < len(TYPE_NAMES)})
        tyscore = sum(TYPE_WEIGHT.get(t, 0) for t in types)

        score = round(tscore + 0.6 * ascore + 0.5 * tyscore, 2)
        fscore = round(ftscore + fascore, 2)
        reasons = []
        if pos_hits:
            reasons.append('dex: ' + ', '.join(pos_hits))
        if neg_hits:
            reasons.append('dex calm: ' + ', '.join(neg_hits))
        if fear_hits:
            reasons.append('dex fear: ' + ', '.join(fear_hits))
        if ascore:
            reasons.append(f'abilities {ascore:+d}')
        if tyscore:
            reasons.append(f'types {tyscore:+d}')

        if national_dex in SPECIAL:
            signed, source = 0, 'legendary/mythical: static encounter only'
        elif national_dex in OVERRIDES and OVERRIDES[national_dex][0] > 0:
            signed, source = OVERRIDES[national_dex][0], 'curated: ' + OVERRIDES[national_dex][1]
        elif national_dex in FEAR_OVERRIDES:
            signed, source = FEAR_OVERRIDES[national_dex][0], 'curated: ' + FEAR_OVERRIDES[national_dex][1]
        elif national_dex in OVERRIDES:
            # Non-aggressive curated override: refine with fear evidence if strong.
            ft = classify_fear(fscore)
            signed = ft
            source = 'curated: ' + OVERRIDES[national_dex][1]
        else:
            agg = classify(score)
            if agg > 0:
                signed, source = agg, 'evidence'
            else:
                signed, source = classify_fear(fscore), 'evidence'
        tier = CALM_IDX + signed
        rows.append({
            'sid': rom_species, 'dex': national_dex, 'name': name, 'tier': TIER_NAMES[tier], 'score': score,
            'fear_score': fscore, 'source': source, 'types': types, 'abilities': abil,
            'evidence': reasons, 'dex_entries': len(texts), 'wild': rom_species in wild,
        })
    return {
        'description': 'Bidirectional overworld temperament for Overworld Encounters. Generated by '
                       'tools/nds/ow_temperament.py; edit OVERRIDES/FEAR_AUDIT there, then re-run.',
        'tiers': {
            'timid': 'spots within 5 tiles; flees when lead >= wild - 5 (with individual PID noise)',
            'shy': 'spots within 4 tiles; flees when lead >= wild + 1',
            'wary': 'spots within 3 tiles; flees when lead >= wild + 5',
            'calm': 'placid or static legendary; never chases or flees (unless repelled)',
            'territorial': 'spots within 3 tiles; chases if wild >= lead - 3, flees if lead >= wild + 12',
            'aggressive': 'spots within 4 tiles; chases if wild >= lead - 7 (plus decaying base aggro), flees if lead >= wild + 20',
            'ferocious': 'spots within 5 tiles; chases if wild >= lead - 15 (plus decaying base aggro), never flees (unless repelled)',
        },
        'species': rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', default=str(ROOT / 'build' / 'nds' / 'bb2_vol1.nds'))
    ap.add_argument('--check', action='store_true', help='verify nds/include/ow_temperament.h matches the JSON')
    args = ap.parse_args()

    if args.check:
        if HEADER_OUT.read_text(encoding='utf-8') != render_header(tiers_from_json()):
            print('nds/include/ow_temperament.h is stale; run tools/nds/ow_temperament.py', file=sys.stderr)
            return 1
        print('nds/include/ow_temperament.h matches data/ow_temperament.json')
        return 0

    doc = audit(Path(args.rom))
    JSON_OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    tiers = tiers_from_json()
    write_header(tiers)
    counts = {n: sum(1 for r in doc['species'] if r['tier'] == n) for n in TIER_NAMES}
    print(f'Wrote {JSON_OUT.relative_to(ROOT)} and {HEADER_OUT.relative_to(ROOT)}: {counts}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
