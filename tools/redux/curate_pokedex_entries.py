#!/usr/bin/env python3
"""Curate the most absurd, outlandish, crazy, silly, or genuinely fascinating
official Pokédex entry for EVERY Pokémon (all 1,025 base species + BB2 forms/Megas)
from research/romhack_analysis.sqlite (`pokedex_entries` across 38 games).

Outputs:
  data/redux/pokedex_entries.json
    - Used by tools/redux/build_redux.py to patch a/0/0/2[442] & a/0/0/2[444]
      (encrypted with BW2 key ((i + 3) * 0x2983) & 0xFFFF)
    - Used by scratch/build_full_guide.py to show both the full official text
      and the source-game badge in the Volume 2 Pokédex!
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

import ndspy.narc
import ndspy.rom

from research.scripts.extract_pokedex_entries import BB2_DEX_FORM_RUNS
from research.scripts.ingest_nds_roms import decode_gen5_text
from research.scripts.init_db import DEFAULT_DB_PATH
from tools.redux.redux_lib import BB2Lookup, build_sid_nat_dex_maps

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / 'data' / 'redux' / 'pokedex_entries.json'
OUT_MEGA_HDR = ROOT / 'nds' / 'include' / 'mega_dex_table.h'
DB_JSON = ROOT / 'research' / 'pokedex_entries_db.json'
BB2_ROM = ROOT / 'roms' / 'boundless_black2.nds'

# Exact BW2 main font (a/0/2/3[0] NFTR HDWC) character advance widths in pixels.
# Reverse-engineered directly from ARM9 GFL_Font_GetGlyphWidth @ 0x020231F8 (verified:
# vanilla BW2 a/0/0/2[442] peaks at exactly 222 px for its 28-tile BmpWin at draw_x=2).
# With OV 296 BmpWin[3] widened to x=1, w=30 (240 px, x=8..248) at draw_x=2 (x=10..248),
# wrapping at DS_MAX_LINE_PX = 236 px gives symmetric 10 px left/right margins and 2 px clip safety!
DS_MAX_LINE_PX = 236
BW2_FONT0_WIDTHS: dict[str, int] = {
    ' ': 4, '!': 5, '"': 6, '#': 6, '$': 7, '%': 6, '&': 6, "'": 5,
    '(': 5, ')': 5, '*': 6, '+': 6, ',': 5, '-': 5, '.': 5, '/': 6,
    '0': 6, '1': 5, '2': 6, '3': 6, '4': 6, '5': 6, '6': 6, '7': 6,
    '8': 6, '9': 6, ':': 5, ';': 5, '<': 5, '=': 6, '>': 5, '?': 6,
    '@': 6, '[': 5, '\\': 6, ']': 5, '^': 6, '_': 6, '`': 5, '{': 6,
    '|': 4, '}': 6, '~': 7,
    'i': 3, 'l': 4, 'f': 5,
    'é': 6, '♂': 7, '♀': 9, '…': 12,
    '\u2018': 5, '\u2019': 5, '\u201c': 6, '\u201d': 6,
}


def exact_px(s: str) -> int:
    """Return exact rendered pixel width in BW2 Font[0] (letter_space = 0).
    All A-Z and remaining lowercase a-z glyphs are exactly 6 px wide."""
    return sum(BW2_FONT0_WIDTHS.get(ch, 6) for ch in s)


def wrap_for_ds(text: str, max_px: int = DS_MAX_LINE_PX, max_lines: int = 3) -> list[str] | None:
    """Word-wrap text into <= max_lines lines using exact BW2 Font[0] pixel widths.
    Returns list of lines if it fits cleanly, or None if too long."""
    words = text.split()
    lines: list[str] = []
    cur = ''
    for w in words:
        cand = f'{cur} {w}'.strip() if cur else w
        if exact_px(cand) <= max_px:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                if len(lines) >= max_lines:
                    return None
            cur = w
            if exact_px(cur) > max_px:
                return None
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        return None
    # Anti-widow polish: if a 3-line wrap strands a single short word on line 3,
    # pull one word down from line 2 ONLY when line 2 stays >= 185 px wide (no right gap!).
    if len(lines) == 3:
        l3_words = lines[2].split()
        l2_words = lines[1].split()
        if len(l3_words) == 1 and exact_px(lines[2]) < 55 and len(l2_words) >= 3:
            new_l2 = ' '.join(l2_words[:-1])
            new_l3 = f'{l2_words[-1]} {lines[2]}'
            if exact_px(new_l2) >= 185 and exact_px(new_l3) <= max_px:
                lines[1] = new_l2
                lines[2] = new_l3
    return lines


def sanitize_for_ds_font(text: str) -> str:
    """Replace non-DS-font Unicode punctuation (em/en/minus dashes, curly quotes) with exact BW2 DS glyphs."""
    t = text.replace('—', ' - ').replace('–', '-').replace('−', '-')
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def condense_to_ds_lines(text: str) -> tuple[str, str]:
    """Fit an official Pokédex entry cleanly into <= 3 lines for BW2's widened Pokédex box.
    Returns (wrapped_text, fit_mode) where fit_mode is one of:
      'verbatim'        - full official entry fits verbatim in <= 3 lines (<= 236 exact px)
      'tightened'       - all sentences preserved via minor non-destructive tightening
      'sentence_subset' - complete self-contained sentence subset (no mid-sentence cut)
      'fallback'        - last-resort clause trim (should be 0 across final curated output!)"""
    text = sanitize_for_ds_font(text)
    wrapped = wrap_for_ds(text, max_px=DS_MAX_LINE_PX, max_lines=3)
    if wrapped:
        return '\n'.join(wrapped), 'verbatim'

    # Try gentle non-destructive tightening first so we keep ALL sentences verbatim in meaning
    t = text
    tighteners = [
        (r'\bThis Pokémon\b', 'It'),
        (r'\bthis Pokémon\b', 'it'),
        (r'\bIt is said that\s+', ''),
        (r'\bLegend has it that\s+', ''),
        (r'\bAccording to legend,\s*', ''),
        (r'\bApparently,\s*', ''),
        (r'\bIt seems that\s+', ''),
        (r'\bIt appears that\s+', ''),
        (r'\bAs a result,\s*', ''),
        (r'\bin order to\b', 'to'),
        (r'\bmore than\b', 'over'),
        (r'\bapproximately\b', 'about'),
        (r'\bextremely\b', 'very'),
        (r'\bimmediately\b', 'instantly'),
        (r'\bcompletely\b', 'fully'),
        (r'\bcontinuously\b', 'constantly'),
    ]
    for pat, rep in tighteners:
        t2 = re.sub(pat, rep, t)
        if t2 and t2[0].islower():
            t2 = t2[0].upper() + t2[1:]
        t = ' '.join(t2.split())
        w = wrap_for_ds(t, max_px=DS_MAX_LINE_PX, max_lines=3)
        if w:
            return '\n'.join(w), 'tightened'

    # Otherwise keep complete self-contained sentences (preferring sentence 0 + as many as fit,
    # or a standalone punchy sentence without a dangling referent!)
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if len(sents) >= 2:
        cands = []
        # Prefix subsets (always self-contained!)
        for k in range(len(sents) - 1, 0, -1):
            sub = ' '.join(sents[:k])
            w = wrap_for_ds(sub, max_px=DS_MAX_LINE_PX, max_lines=3)
            if w:
                cands.append((score_text_raw(sub) + len(sub) * 0.06 + 2.0, w))
        # Standalone non-first sentences ONLY if they don't start with dangling referents
        dangling = re.compile(r'^(Once |Since |According to some|On the bright side|However|Instead|Therefore|Because of this|For this reason|As a result|Still,|Yet )', re.I)
        for s in sents[1:]:
            if dangling.match(s) or re.search(r'\b(her death|create one|these spores|this way|doing so)\b', s, re.I):
                continue
            w = wrap_for_ds(s, max_px=DS_MAX_LINE_PX, max_lines=3)
            if w:
                cands.append((score_text_raw(s) + len(s) * 0.08, w))
        if cands:
            cands.sort(key=lambda x: -x[0])
            return '\n'.join(cands[0][1]), 'sentence_subset'

    # Fallback: clean sentence-boundary or clause-boundary fit (NEVER leaving a trailing preposition/auxiliary!)
    bad_end = {'a', 'an', 'the', 'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'as', 'and', 'or', 'but', 'that', 'which', 'who', 'its', 'their', 'his', 'her', 'would', 'could', 'should', 'will', 'can', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'into', 'onto', 'over', 'under', 'through', 'it', 'too', 'very', 'so', 'even', 'only'}
    words = t.split()
    while len(words) > 5:
        words.pop()
        if words[-1].rstrip(',;:-').lower() in bad_end:
            continue
        cand = ' '.join(words).rstrip(',;:- ') + '.'
        w = wrap_for_ds(cand, max_px=DS_MAX_LINE_PX, max_lines=3)
        if w:
            return '\n'.join(w), 'fallback'
    return '\n'.join(wrap_for_ds(t[:115] + '.', max_px=DS_MAX_LINE_PX, max_lines=3) or [t[:40]]), 'fallback'


# =============================================================================
# Hall-of-Fame Hand-Curated Iconic Entries (dex_number -> preferred game_slug(s))
# Each maps directly to a real verbatim entry in our SQLite `pokedex_entries` DB!
# =============================================================================
HALL_OF_FAME: dict[int, list[str]] = {
    # Gen 1 Classics
    9:   ['ruby', 'emerald'],                  # Blastoise hydro pumps punch through thick steel
    10:  ['sun', 'moon'],                      # Caterpie: awful stench / devoured by birds
    11:  ['red', 'silver'],                    # Metapod: tender inside, barely moves
    15:  ['legends_arceus', 'emerald'],        # Beedrill: swarms and attacks relentlessly
    18:  ['red', 'yellow'],                    # Pidgeot: flies at Mach 2 speed
    22:  ['sun', 'moon'],                      # Fearow: snatches food right out of people's hands
    25:  ['yellow', 'red'],                    # Pikachu: yank its tail and it bites / lightning storms
    26:  ['firered', 'legends_arceus'],        # Raichu: 100,000 volts faints an Indian elephant!
    34:  ['scarlet', 'sapphire'],              # Nidoking: steel-hard tail snaps telephone poles
    38:  ['moon', 'legends_arceus'],           # Ninetales: grab a tail = 1,000-year curse!
    40:  ['moon', 'sun'],                      # Wigglytuff: inhales air to inflate 20x its size!
    42:  ['sun', 'moon'],                      # Golbat: drinks so much blood it gets too heavy to fly!
    46:  ['moon', 'legends_arceus'],           # Paras: mushrooms steal its nutrients
    47:  ['sun', 'gold'],                      # Parasect: bug host is drained; the mushroom controls it!
    50:  ['sun', 'moon'],                      # Diglett: nobody knows what's underground
    54:  ['sun', 'yellow'],                    # Psyduck: constant headache unleashes psychic power
    57:  ['sun', 'moon'],                      # Primeape: gets so angry it literally DIES, looking peaceful!
    64:  ['firered', 'emerald'],               # Kadabra: boy with psychic power woke up as Kadabra!
    65:  ['red', 'platinum'],                  # Alakazam: IQ of 5,000; outperforms a supercomputer!
    68:  ['gold', 'yellow'],                   # Machamp: 1,000 punches in 2 seconds; moves mountains!
    71:  ['silver', 'emerald'],                # Victreebel: melts even hard bones inside its acid stomach!
    73:  ['moon', 'ultra_sun'],                # Tentacruel: 80 tentacles trap prey and weaken them with poison
    78:  ['red', 'silver'],                    # Rapidash: gallops at 150 mph
    79:  ['sun', 'moon'],                      # Slowpoke: takes 5 seconds to feel pain; tail is a delicacy!
    80:  ['moon', 'sun'],                      # Slowbro: Shellder venom numbs pain; forgets everything if it falls off!
    83:  ['sword', 'silver'],                  # Farfetch'd: almost hunted to extinction—tastes great with its own leek!
    85:  ['ruby', 'emerald'],                  # Dodrio: three heads represent joy, sadness, and anger; argue constantly!
    88:  ['moon', 'sun'],                      # Grimer: born from X-rayed sludge; eats toxic waste!
    89:  ['sun', 'moon'],                      # Muk: single drop turns a pool rancid!
    91:  ['moon', 'silver'],                   # Cloyster: shell harder than diamond—even a bomb can't crack it!
    92:  ['firered', 'sun'],                   # Gastly: topples an Indian elephant in 2 seconds with poison gas!
    93:  ['silver', 'moon'],                   # Haunter: licking drains life until victim shakes to death!
    94:  ['sun', 'firered'],                   # Gengar: steals lives from shadows / claims victims in mountains!
    96:  ['moon', 'sun'],                      # Drowzee: eats dreams—if you sleep by it, it shows you dreams it ate!
    97:  ['firered', 'moon'],                  # Hypno: once carried away a child it hypnotized!
    101: ['sapphire', 'ruby'],                 # Electrode: explodes at the slightest jolt—literally out of boredom!
    104: ['yellow', 'crystal'],                # Cubone: wears the skull of its deceased mother!
    105: ['moon', 'sun'],                      # Marowak: gets bones from a hidden Marowak graveyard!
    108: ['sun', 'moon'],                      # Lickitung: 6-foot tongue leaves a numbing rash!
    110: ['moon', 'scarlet'],                  # Weezing: toxic gas diluted to perfection makes top-grade perfume!
    122: ['sword', 'scarlet'],                 # Mr. Mime: interrupt its pantomime and it slaps you with broad hands!
    124: ['gold', 'silver'],                   # Jynx: speaks in a language that sounds human—nobody understands it!
    127: ['moon', 'sun'],                      # Pinsir: snaps thick logs in half; hates cold and sleeps underground!
    128: ['moon', 'sun'],                      # Tauros: whips itself into a frenzy with its own tails!
    129: ['platinum', 'sun'],                  # Magikarp: pathetic, weak, can barely leap 7 feet!
    130: ['silver', 'platinum'],               # Gyarados: once it appears, rage never stops until everything is ashes!
    132: ['yellow', 'moon'],                   # Ditto: turns into a rock when sleeping; messes up faces when laughing!
    137: ['sun', 'legends_arceus'],            # Porygon: copy-protected; survives in outer space!
    143: ['silver', 'moon'],                   # Snorlax: eats 900 lbs a day—even moldy rotten food is fine!
    149: ['gold', 'sun'],                      # Dragonite: circles the globe in 16 hours!
    150: ['red', 'sapphire'],                  # Mewtwo: created after horrific gene-splicing experiments!

    # Gen 2 Classics
    169: ['sun', 'moon'],                      # Crobat: sneaks up silently on four wings and drains blood!
    171: ['gold', 'silver'],                   # Lanturn: light illuminates the ocean surface from over 3 miles deep!
    172: ['gold', 'sun'],                      # Pichu: shocks itself when startled!
    173: ['sun', 'moon'],                      # Cleffa: silhouette like a star; arrives on shooting stars!
    177: ['gold', 'emerald'],                  # Natu: stares intently and hops away if you move!
    178: ['gold', 'silver'],                   # Xatu: stands frozen all day—terrified of the future it sees!
    185: ['gold', 'silver'],                   # Sudowoodo: pretends to be a tree; flees immediately if it rains!
    190: ['gold', 'platinum'],                 # Aipom: uses its tail so much its real hands became clumsy!
    195: ['heartgold', 'moon'],                # Quagsire: slams its head into boats and boulders and doesn't care!
    198: ['gold', 'platinum'],                 # Murkrow: feared as an omen of misfortune; steals shiny things!
    200: ['gold', 'moon'],                     # Misdreavus: yanks hair and screams just to feed on your fear!
    201: ['gold', 'platinum'],                 # Unown: which came first—writing or Unown?
    202: ['sapphire', 'platinum'],             # Wobbuffet: desperately hides its black tail (the secret brain!)
    203: ['gold', 'ruby'],                     # Girafarig: its tail has a tiny brain that bites anyone sneaking up!
    205: ['gold', 'silver'],                   # Forretress: shoots bits of its shell; nobody has ever seen inside!
    206: ['gold', 'silver'],                   # Dunsparce: bores backward into the ground frantically if spotted!
    213: ['gold', 'silver'],                   # Shuckle: ferments berries into delicious juice inside its shell!
    215: ['moon', 'ultra_sun'],                # Sneasel: viciously raids Pidgey nests for eggs!
    219: ['platinum', 'sapphire'],             # Magcargo: 18,000 degrees F—hotter than the surface of the Sun!
    224: ['gold', 'silver'],                   # Octillery: steals other Pokémon's nests to sleep in!
    225: ['gold', 'moon'],                     # Delibird: shares food with lost mountaineers—or throws exploding gifts!
    229: ['gold', 'platinum'],                 # Houndoom: burn from its flames causes pain that NEVER goes away!
    233: ['platinum', 'sword'],                # Porygon2: upgraded with AI—started learning things it wasn't taught!
    235: ['gold', 'moon'],                     # Smeargle: oozes paint from its tail to mark territory!
    248: ['silver', 'platinum'],               # Tyranitar: invincible body; topples mountains and forces mapmakers to redraw maps!

    # Gen 3 Classics
    267: ['platinum', 'legends_arceus'],       # Beautifly: aggressive—stabs prey with coiled mouth and drains fluids!
    272: ['ruby', 'emerald'],                  # Ludicolo: festive music fills its cells with energy so it can't stop dancing!
    275: ['ruby', 'emerald'],                  # Shiftry: dreaded forest guardian; whips up 100-ft/sec winds!
    282: ['sapphire', 'platinum'],             # Gardevoir: creates a small black hole to protect its Trainer!
    289: ['ruby', 'emerald'],                  # Slaking: world's laziest Pokémon—only rolls over when all reachable grass is gone!
    292: ['ruby', 'sapphire'],                 # Shedinja: peering into the crack on its back steals your soul!
    295: ['ruby', 'emerald'],                  # Exploud: bellows heard 6 miles away, triggers earthquakes!
    299: ['ruby', 'moon'],                     # Nosepass: magnetic nose always points north—can't even face another Nosepass!
    302: ['moon', 'ruby'],                     # Sableye: eats gemstones (and Carbink!); feared for stealing spirits!
    303: ['ruby', 'moon'],                     # Mawile: tricks foes with cute face then chomps them with giant steel jaws!
    319: ['ruby', 'moon'],                     # Sharpedo: "Bully of the Sea"—tears through iron tanker hulls at 75 mph!
    321: ['emerald', 'sun'],                   # Wailord: biggest Pokémon—leaps out of the sea to stun prey with splash!
    324: ['ruby', 'emerald'],                  # Torkoal: burns coal inside its shell; blows smoke like a locomotive!
    325: ['black_2', 'scarlet'],               # Spoink: dies instantly if it stops bouncing!
    327: ['ruby', 'sun'],                      # Spinda: 1 in 4 billion odds of identical spots; staggers to dodge attacks!
    332: ['sapphire', 'platinum'],             # Cacturne: stalks exhausted desert travelers in packs at night!
    344: ['ruby', 'platinum'],                 # Claydol: ancient mud doll brought to life by mysterious rays!
    352: ['ruby', 'emerald'],                  # Kecleon: changes color—except the zigzag stripe on its belly!
    354: ['emerald', 'sun'],                   # Banette: abandoned doll filled with grudge hunting the child who tossed it!
    355: ['platinum', 'shield'],               # Duskull: loves crying children; chases bad kids until dawn!
    356: ['emerald', 'platinum'],              # Dusclops: hollow body like a black hole—anything sucked in never returns!
    359: ['sun', 'moon'],                      # Absol: blamed for disasters it only tries to warn humans about!
    362: ['moon', 'sun'],                      # Glalie: freezes prey solid and eats them leisurely like a popsicle!
    368: ['emerald', 'ultra_sun'],             # Gorebyss: inserts thin mouth into prey and drains its body fluids!
    376: ['moon', 'ultra_moon'],               # Metagross: four brains beat a supercomputer; pins prey and eats with stomach mouth!

    # Gen 4 Classics
    399: ['platinum', 'legends_arceus'],       # Bidoof: nerves of steel—nothing can perturb it!
    402: ['platinum', 'legends_arceus'],       # Kricketune: DELELELE WHOOOOP—melodies express emotions!
    425: ['moon', 'legends_arceus'],           # Drifloon: steals children; soul spills out screaming if it bursts!
    426: ['sun', 'legends_arceus'],            # Drifblim: carries people and Pokémon off—nobody knows where!
    430: ['platinum', 'moon'],                 # Honchkrow: merciless mob boss—never forgives a minion's failure!
    442: ['diamond', 'legends_arceus'],        # Spiritomb: 108 malevolent spirits bound to a keystone for 500 years!
    452: ['platinum', 'legends_arceus'],       # Drapion: can turn a car into scrap metal; proud of its terrifying strength!
    454: ['platinum', 'legends_arceus'],       # Toxicroak: one scratch from its knuckle claws can be fatal!
    474: ['platinum', 'sword'],                # Porygon-Z: dubious software patch caused bizarre erratic behavior!
    477: ['platinum', 'legends_arceus'],       # Dusknoir: radio waves from the spirit world command it to take people there!
    478: ['moon', 'ultra_sun'],                # Froslass: freezes humans/Pokémon it likes and displays them in its lair!
    479: ['platinum', 'sword'],                # Rotom: enters appliances just to wreak mischief!
    486: ['platinum', 'diamond'],              # Regigigas: literally towed the continents with ropes!
    491: ['diamond', 'platinum'],              # Darkrai: plunges people into endless nightmares to protect itself!

    # Gen 5 Classics
    528: ['black', 'sword'],                   # Swoobat: ultrasonic waves strong enough to shatter concrete!
    555: ['black', 'white'],                   # Darmanitan: internal fire burns at 2,500°F; punches demolish dump trucks!
    562: ['black', 'white'],                   # Yamask: holds a mask of its former human face and cries looking at it!
    563: ['white', 'black_2'],                 # Cofagrigus: swallows grave robbers and turns them into mummies!
    568: ['black', 'moon'],                    # Trubbish: born from a chemical reaction between trash and industrial waste!
    569: ['moon', 'sun'],                      # Garbodor: blasts toxic sludge from its right arm; belches poison gas!
    576: ['black', 'white'],                   # Gothitelle: sees the exact lifespan of its Trainer in the stars!
    584: ['moon', 'sun'],                      # Vanilluxe: if both heads get angry at once, it buries everything in a blizzard!
    592: ['white', 'black_2'],                 # Frillish: paralyzes prey and drags them 5 miles down to the ocean floor!
    593: ['black', 'white'],                   # Jellicent: sinks ships that wander into its territory and drinks life energy!
    607: ['black', 'white'],                   # Litwick: pretends to guide lost travelers while draining their life force!
    608: ['white', 'black_2'],                 # Lampent: lurks near hospitals waiting for spirits to pass on!
    609: ['white', 'black_2'],                 # Chandelure: burns up spirits—the body stays behind while the soul wanders forever!
    612: ['black_2', 'scarlet'],               # Haxorus: tusks slice cleanly through steel beams!
    625: ['black', 'ultra_sun'],               # Bisharp: leads a ruthless pack of Pawniard and delivers the finishing blow!
    635: ['black', 'sword'],                   # Hydreigon: savage brute that attacks anything that moves!
    637: ['black', 'scarlet'],                 # Volcarona: replaced the sun when volcanic ash darkened the sky!

    # Gen 6 Classics
    658: ['x', 'y'],                           # Greninja: compresses water into razor shuriken that split metal!
    677: ['x', 'y'],                           # Espurr: stares blankly—barely containing psychic power to blast 300 feet!
    679: ['y', 'sword'],                       # Honedge: grab its hilt and its blue cloth wraps your arm and drains your life!
    680: ['y', 'sword'],                       # Doublade: two swords communicate telepathically to shred foes!
    681: ['y', 'sword'],                       # Aegislash: manipulates kings and people using spectral power!
    687: ['x', 'ultra_sun'],                   # Malamar: strongest hypnosis in existence—has altered human history!
    700: ['y', 'moon'],                        # Sylveon: ribbonlike feelers soothe prey right before it strikes!
    705: ['moon', 'legends_arceus'],           # Sliggoo: can't tell friends from food—dissolves anything with mucus!
    707: ['x', 'moon'],                        # Klefki: steals keys and never lets go; rattles them to threaten foes!
    708: ['y', 'moon'],                        # Phantump: stumps possessed by the spirits of children who died lost in the woods!
    709: ['y', 'moon'],                        # Trevenant: traps anyone who harms the forest so they can never leave!
    711: ['y', 'moon'],                        # Gourgeist: sings joyfully while strangling prey and watching them suffer!
    717: ['y', 'x'],                           # Yveltal: when its life ends, it absorbs the life energy of every living thing!

    # Gen 7 Classics (Peak Unhinged Pokédex Era!)
    735: ['sun', 'moon'],                      # Gumshoos: stakes out prey relentlessly—falls asleep on the spot at dusk!
    747: ['sun', 'moon'],                      # Mareanie: poisons foes then feasts on Corsola branches!
    748: ['sun', 'moon'],                      # Toxapex: leaves Corsola bits strewn behind; 3 days of agonizing pain!
    752: ['moon', 'sun'],                      # Araquanid: stuffs prey inside its water bubble to drown them!
    756: ['sun', 'moon'],                      # Shiinotic: lures lost forest wanderers to sleep and drains their vitality!
    758: ['sun', 'moon'],                      # Salazzle: keeps a reverse harem of male Salandit mesmerized by pheromones!
    759: ['sun', 'moon'],                      # Stufful: adorable plush bear that hates hugs and flails with pro-wrestler force!
    760: ['moon', 'sun'],                      # Bewear: hugs its beloved Trainer so tightly it snaps their spine!
    769: ['sun', 'moon'],                      # Sandygast: put your hand in its mouth and it controls you to pile more sand!
    770: ['sun', 'moon'],                      # Palossand: buries the dried-up bones of its drained victims beneath its castle!
    771: ['sun', 'moon'],                      # Pyukumuku: ejects its own internal organs to punch foes; tourists chuck them!
    774: ['sun', 'moon'],                      # Minior: falls from the ozone layer; vanishes if its shell breaks!
    775: ['sun', 'moon'],                      # Komala: born asleep, lives asleep, dies asleep!
    778: ['sun', 'ultra_sun'],                 # Mimikyu: a scholar who peeked under its rag died of mysterious shock!
    780: ['ultra_sun', 'moon'],                # Drampa: if a child it loves is bullied, it burns the bully's house down!
    781: ['sun', 'moon'],                      # Dhelmise: swings a giant anchor hard enough to KO a Wailord in one hit!
    793: ['sun', 'moon'],                      # Nihilego: neurotoxin parasite that hijacks hosts!
    794: ['sun', 'moon'],                      # Buzzwole: flexes its absurdly swollen muscles as a greeting or threat!
    799: ['sun', 'moon'],                      # Guzzlord: devours mountains and buildings yet leaves zero droppings!

    # Gen 8 Classics
    823: ['sword', 'scarlet'],                 # Corviknight: banned from taxi service in Paldea because Tinkaton snipes it!
    854: ['sword', 'shield'],                  # Sinistea: tastes awful—drains the life force of anyone who drinks it!
    855: ['sword', 'shield'],                  # Polteageist: leaves leftovers unguarded and it multiplies!
    856: ['sword', 'shield'],                  # Hatenna: flees immediately from anyone with strong emotions!
    857: ['sword', 'shield'],                  # Hattrem: no matter who you are, if you bring strong feelings, it beats you silent!
    858: ['shield', 'violet'],                 # Hatterene: "Forest Witch"—if you're too loud, it tears you apart!
    861: ['sword', 'shield'],                  # Grimmsnarl: hair wraps like muscle fibers strong enough to overwhelm Machamp!
    864: ['sword', 'shield'],                  # Cursola: touch its ectoplasmic shell and you turn stiff as stone!
    867: ['sword', 'shield'],                  # Runerigus: ancient curse in a clay tablet absorbs souls!
    869: ['sword', 'shield'],                  # Alcremie: hands out whipped-cream berries—don't eat the cream if it's angry!
    870: ['sword', 'shield'],                  # Falinks: six little guys in formation—five troopers and one brass!
    875: ['sword', 'shield'],                  # Eiscue: floated down from a frigid land—its head is an ice cube!
    877: ['sword', 'shield'],                  # Morpeko: gets hangry so fast it changes personality and type!
    880: ['sword', 'shield'],                  # Dracozolt: hilarious fake paleontologist lore—went extinct after eating all plants!
    881: ['sword', 'shield'],                  # Arctozolt: shivered so hard it went extinct!
    882: ['shield', 'sword'],                  # Dracovish: ran 40 mph—could only breathe underwater, so it went extinct!
    883: ['sword', 'shield'],                  # Arctovish: mouth is on top of its head so it couldn't eat!
    885: ['sword', 'shield'],                  # Dreepy: reborn ghost that's pathetically weak—couldn't beat a child!
    887: ['sword', 'shield'],                  # Dragapult: fires its own Dreepy babies at Mach speeds—and they LOVE it!
    890: ['sword', 'shield'],                  # Eternatus: arrived in a meteorite 20,000 years ago!

    # Gen 9 Classics
    915: ['scarlet', 'violet'],                # Lechonk: looks fat, actually all muscle from foraging!
    924: ['scarlet', 'violet'],                # Tandemaus: splits any food perfectly in half!
    925: ['scarlet', 'violet'],                # Maushold: two little ones just showed up one day—nobody knows how!
    937: ['scarlet', 'violet'],                # Ceruledge: fiery blades burn with the bitter grudges of a fallen swordsman!
    949: ['scarlet', 'violet'],                # Toedscruel: runs 30 mph on slender legs—hates being watched!
    957: ['scarlet', 'violet'],                # Tinkatink: swings a handmade iron rattle—gets bullied by metal-eaters!
    958: ['scarlet', 'violet'],                # Tinkatuff: attacks Pawniard/Bisharp packs just to forge a better hammer!
    959: ['scarlet', 'violet'],                # Tinkaton: launches rocks with a 220-lb hammer to snipe flying Corviknight!
    964: ['scarlet', 'violet'],                # Palafin: nobody has ever witnessed the moment it transforms into a hero!
    971: ['scarlet', 'violet'],                # Greavard: friendly ghost puppy that accidentally drains your life force!
    972: ['scarlet', 'violet'],                # Houndstone: most loyal dog—disturb the tombstone on its head and it snaps!
    977: ['scarlet', 'violet'],                # Dondozo: huge glutton, terrible at hunting—teams up with Tatsugiri!
    978: ['scarlet', 'violet'],                # Tatsugiri: pretends to be dead sushi to lure birds, then commands Dondozo!
    979: ['scarlet', 'violet'],                # Annihilape: got SO furious its spirit broke free from its mortal body!
    980: ['scarlet', 'violet'],                # Clodsire: carries Wooper across rivers; counters attackers with thick poison spikes!
    983: ['scarlet', 'violet'],                # Kingambit: commands armies purely by brute force—terrible at complex strategy!
    999: ['scarlet', 'violet'],                # Gimmighoul: forces travelers to collect coins for its chest!
    1000: ['scarlet', 'violet'],               # Gholdengo: body of 1,000 coins; gets along with everyone!
    1004: ['scarlet', 'violet'],               # Chi-Yu: 5,400°F flames melt rock and sand into a sea of lava it swims through!
    1025: ['scarlet', 'violet'],               # Pecharunt: feeds toxic mochi that hijacks people's minds!
}

# =============================================================================
# Mega / Primal / Ultra / Gigantamax Hall-of-Fame (dex:form -> preferred slug(s))
# Always hand-picks the most absurd, hilarious, silly, or unhinged official entry!
# =============================================================================
MEGA_HALL_OF_FAME: dict[str, list[str]] = {
    # Classic Megas (Gen 6/7 Sun/Moon/USUM/Let's Go/Legends: Z-A)
    '6:2':   ['lets_go_pikachu', 'legends_za'],     # Mega Charizard Y: faster & more maneuverable than a jet fighter!
    '65:1':  ['moon', 'sun'],                       # Mega Alakazam: one glance reveals your entire life from birth to death!
    '80:2':  ['ultra_moon', 'lets_go_pikachu'],     # Mega Slowbro: swallowed whole by Shellder—"It's pretty comfortable in there, too."
    '94:1':  ['lets_go_pikachu', 'ultra_sun'],      # Mega Gengar: caused a stir one time when it stuck just ONE LEG out of a wall!
    '115:1': ['moon', 'ultra_sun'],                 # Mega Kangaskhan: kid is good ONLY at fighting, mom worries about its future!
    '127:1': ['ultra_sun', 'legends_za'],           # Mega Pinsir: so happy it can finally fly that it rarely touches the ground!
    '130:1': ['sun', 'ultra_moon'],                 # Mega Gyarados: brain shuts down everything except destructive instinct to burn!
    '142:1': ['ultra_sun', 'moon'],                 # Mega Aerodactyl: Mega Evolution burdens its body so it's incredibly irritated!
    '150:1': ['legends_za', 'lets_go_pikachu'],     # Mega Mewtwo X: 1-ton grip strength, sprints 100 meters in two seconds flat!
    '181:1': ['ultra_sun', 'ultra_moon'],           # Mega Ampharos: excess energy stimulates its genes and grows its lost wool back!
    '212:1': ['ultra_sun', 'moon'],                 # Mega Scizor: stores so much excess energy its body literally starts to melt!
    '214:1': ['ultra_moon', 'ultra_sun'],           # Mega Heracross: gets terrible post-workout muscle soreness when Mega ends!
    '229:1': ['ultra_sun', 'legends_za'],           # Mega Houndoom: red claws and tail tips are melting from painful internal heat!
    '248:1': ['ultra_sun', 'ultra_moon'],           # Mega Tyranitar: back split right open—pure rage is the only thing keeping it moving!
    '302:1': ['ultra_sun', 'moon'],                 # Mega Sableye: chest gemstone expands, rips through its skin, and falls out!
    '303:1': ['ultra_moon', 'ultra_sun'],           # Mega Mawile: two sets of jaws thrash with a will of their own, dusting boulders!
    '310:1': ['ultra_moon', 'ultra_sun'],           # Mega Manectric: too much electricity built up, irritating it; lightning speed!
    '319:1': ['ultra_sun', 'moon'],                 # Mega Sharpedo: Mega energy courses through old scars causing sharp pain!
    '354:1': ['ultra_sun', 'ultra_moon'],           # Mega Banette: cursing power so amplified it can't help cursing its own Trainer!
    '359:1': ['ultra_sun', 'ultra_moon'],           # Mega Absol: dislikes fighting so it REALLY hates changing to this form!
    '362:1': ['moon', 'ultra_moon'],                # Mega Glalie: freezes prey instantly, but jaw is dislocated so it can't eat them!
    '373:1': ['moon', 'sun'],                       # Mega Salamence: may turn on its own Trainer—dubbed "the blood-soaked crescent"!
    '376:1': ['ultra_moon', 'ultra_sun'],           # Mega Metagross: sore loser—digs claws into foe and starts explosion countdown!
    '428:1': ['ultra_moon', 'ultra_sun'],           # Mega Lopunny: shed any fur that got in the way of its combative attacks!
    '445:1': ['moon', 'ultra_sun'],                 # Mega Garchomp: proud wings turned into scythes, sending it mad with rage!
    '448:1': ['moon', 'ultra_sun'],                 # Mega Lucario: fighting style summed up in a single word: heartless!
    '800:3': ['ultra_sun', 'ultra_moon'],           # Ultra Necrozma: fires laser beams from all over its body!

    # Gigantamax-as-Mega ("Mega ... G") — Sword & Shield Peak Absurdity!
    '3:2':   ['shield', 'sword'],                   # Mega Venusaur G: volcanic eruption of pollen that makes people faint!
    '6:3':   ['shield', 'sword'],                   # Mega Charizard G: flame burns hotter than 3,600°F and climbs when it roars!
    '9:2':   ['sword', 'shield'],                   # Mega Blastoise G: terrible at aiming—just fires all 31 cannons over and over and over!
    '12:1':  ['shield', 'sword'],                   # Mega Butterfree G: traps foes in a tornado that blows away a 10-ton truck!
    '25:15': ['shield', 'sword'],                   # Mega Pikachu G: smashes foes with bolt-shaped tail like a lightning strike!
    '52:3':  ['shield', 'sword'],                   # Mega Meowth G: body grew incredibly long & coin grew huge (Longcat canonized!)
    '68:1':  ['shield', 'sword'],                   # Mega Machamp G: once casually lifted a huge ship in trouble and carried it to port!
    '94:2':  ['shield', 'sword'],                   # Mega Gengar G: stand before its mouth and hear loved ones' voices calling out!
    '99:1':  ['shield', 'sword'],                   # Mega Kingler G: spews strongly alkaline bubbles that quickly melt opponents away!
    '131:1': ['sword', 'shield'],                   # Mega Lapras G: over 5,000 people ride on its shell without the slightest swaying!
    '133:1': ['shield', 'sword'],                   # Mega Eevee G: so friendly it tries to play with everyone—and crushes them!
    '143:1': ['shield', 'sword'],                   # Mega Snorlax G: size of a mountain—and moves about as much as one as well!
    '569:1': ['sword', 'shield'],                   # Mega Garbodor G: toxic gas congeals into giant masses shaped like discarded toys!
    '809:1': ['shield', 'sword'],                   # Mega Melmetal G: shoots belly-hole electric beams that vaporize foes in one shot!
    '812:1': ['shield', 'sword'],                   # Mega Rillaboom G: became one with its forest of drums and shakes all of Galar!
    '815:1': ['shield', 'sword'],                   # Mega Cinderace G: fireball diameter exceeds 300 feet!
    '818:1': ['shield', 'sword'],                   # Mega Inteleon G: sniping a rolling berry from over 9 miles away is a piece of cake!
    '823:1': ['shield', 'sword'],                   # Mega Corviknight G: launches eight autonomous "blade birds" feathers!
    '826:1': ['shield', 'sword'],                   # Mega Orbeetle G: could mind-control every living being in its vicinity!
    '834:1': ['shield', 'sword'],                   # Mega Drednaw G: chewed up an entire mountain and used the rubble to stop a flood!
    '839:1': ['shield', 'sword'],                   # Mega Coalossal G: served as a giant space heater during a Galar cold wave!
    '844:1': ['sword', 'shield'],                   # Mega Sandaconda G: over 1,000,000 tons of sand swirl around its body!
    '849:2': ['shield', 'sword'],                   # Mega Toxtricity G: own poison hit its brain—rampages spilling toxic sweat!
    '851:1': ['sword', 'shield'],                   # Mega Centiskorch G: 1,800°F heat waves incinerate its enemies!
    '858:1': ['shield', 'sword'],                   # Mega Hatterene G: fires lightning from tentacles—known as the Raging Goddess!
    '861:1': ['sword', 'shield'],                   # Mega Grimmsnarl G: transforms its LEG HAIR into terrain-boring drill kicks!
    '869:1': ['shield', 'sword'],                   # Mega Alcremie G: launches swarms of 100,000-kilocalorie whipped-cream missiles!
    '879:1': ['sword', 'shield'],                   # Mega Copperajah G: one trunk blast could level mountains and change the landscape!
    '884:1': ['sword', 'shield'],                   # Mega Duraludon G: literally turned into a glowing skyscraper!
    '892:2': ['sword', 'shield'],                   # Mega Urshifu G (Single Strike): terrifying shout rids the world of malevolence!
    '892:3': ['shield', 'sword'],                   # Mega Urshifu G (Rapid Strike): a single glare takes the lives of evil people!
}

# =============================================================================
# Regional & Alternate Form Hall-of-Fame (dex:form -> preferred slug(s))
# Curates bank 442 slots 1109..1270 for BOTH the in-game Pokédex & Strategy Guide!
# =============================================================================
FORM_HALL_OF_FAME: dict[str, list[str]] = {
    '26:1':  ['lets_go_pikachu', 'ultra_sun'],      # Alolan Raichu: loves pancakes prepared with a secret Alolan recipe!
    '38:1':  ['ultra_sun', 'sun'],                  # Alolan Ninetales: guides people down the mountain just so they'll hurry up and leave!
    '51:1':  ['sun', 'moon'],                       # Alolan Dugtrio: keeping any of its fallen golden hairs brings bad luck!
    '52:1':  ['moon', 'sun'],                       # Alolan Meowth: dirtied coin sends it into a hysterical rage!
    '53:1':  ['ultra_sun', 'sun'],                  # Alolan Persian: lovely face, brutally tortures weakened prey!
    '76:1':  ['moon', 'sun'],                       # Alolan Golem: fires nearby Geodude from its back when out of boulders!
    '80:1':  ['scarlet', 'shield'],                 # Galarian Slowbro: Shellder faints from Slowbro's toxins while blissful over the taste!
    '103:1': ['ultra_moon', 'scarlet'],             # Alolan Exeggutor: swings its neck like a whip—makes itself dizzy too!
    '105:1': ['ultra_moon', 'sun'],                 # Alolan Marowak: cursed bone flames that no amount of water can extinguish!
    '110:1': ['sword', 'shield'],                   # Galarian Weezing: inhales polluted air and expels purified air from its top hats!
    '222:1': ['sword', 'shield'],                   # Galarian Corsola: looks like a stone—will curse you if you kick it!
    '554:1': ['shield', 'sword'],                   # Galarian Darumaka: freezes its breath into snowballs for playful snowball fights!
    '562:1': ['sword', 'legends_za'],               # Galarian Yamask: cursed clay slab possessed the Yamask and absorbs its dark power!
    '618:1': ['shield', 'sword'],                   # Galarian Stunfisk: conspicuous lips lure prey before clamping jagged steel bear-trap fins!
    '678:1': ['sword', 'shield'],                   # Meowstic Female: if they don't get what they want, they torment you with psychic powers!
    '706:1': ['legends_arceus', 'scarlet'],         # Hisuian Goodra: loathes solitude and is extremely clingy—runs riot if left alone!
    '741:3': ['moon', 'sun'],                       # Oricorio Sensu: summons the dead with dreamy dancing to curse its enemies!
    '800:2': ['ultra_sun', 'sword'],                # Necrozma Dawn Wings: Lunala no longer has a will of its own!
    '898:1': ['shield', 'sword'],                   # Calyrex Ice Rider: casually moved an entire forest overnight!
}

MEGA_DS_FORM_LABEL_OVERRIDES: dict[str, str] = {
    '678:2': 'Mega Meowstic (M)',
    '678:3': 'Mega Meowstic (F)',
    '892:2': 'Single Strike G',
    '892:3': 'Rapid Strike G',
    '978:3': 'Mega Curly Form',
    '978:4': 'Mega Droopy Form',
    '978:5': 'Mega Stretchy Form',
}

# Faithful, complete-sentence DS 3-line fits (<= 218 px / 40 chars per line) for single-entry or
# Hall-of-Fame Megas/Forms whose full verbatim sentence exceeds 3 DS lines (the full verbatim text
# is ALWAYS preserved intact in `text_full` for the Strategy Guide!).
DS_TEXT_OVERRIDES: dict[str, str] = {
    # Megas (keyed by 'mega:<dex>:<form>')
    'mega:12:1':  'Traps foes in a tornado strong enough to blow away a 10-ton truck, then finishes them with toxic scales.',
    'mega:25:15': 'Smashes foes with its bolt-shaped tail, delivering a surge of electricity equal to a lightning strike.',
    'mega:26:2':  'Resembles an X as it flies through the air with 50 million volts sparking from its ears and forked tail.',
    'mega:52:3':  'Gigantamax power has made its body absurdly long and the coin on its forehead enormously large.',
    'mega:130:1': 'Mega Evolution alters its brain, leaving only a destructive instinct to burn everything to cinders.',
    'mega:133:1': 'Now even friendlier and more innocent, it tries to play with anyone nearby - crushing them under its bulk.',
    'mega:160:1': 'Uses its arms and hoodlike fin to form giant jaws with a bite 10 times stronger than its real jaws.',
    'mega:208:1': 'To defend against attacks, it uses magnetism to control pieces of its hard shell that have flaked off.',
    'mega:214:1': 'A rush of energy bulks it up, but when Mega Evolution ends, it suffers terrible muscle soreness.',
    'mega:229:1': 'Its red claws and tail tip melt from intense internal heat that is painful even to Houndoom itself.',
    'mega:260:1': 'Water inside its body boosts its already enlarged muscles using the principles of a hydraulic pump.',
    'mega:306:1': 'Mega Evolution turns the iron inside its body into steel armor that covers Mega Aggron completely.',
    'mega:323:1': 'When its rage reaches a boiling point, the huge volcano on its back erupts violently with molten lava.',
    'mega:384:1': 'A shooting star streaking across the night sky may really be Mega Rayquaza chasing a meteoroid.',
    'mega:448:2': 'Cloaked fully in its aura, Mega Lucario Z parries every attack, battling as if gracefully dancing.',
    'mega:460:1': 'The buds on its back sprout into giant icicles that whip up massive blizzards of -22 degrees F.',
    'mega:478:1': 'Uses eerie ghost-infused cold air to freeze even intangible things like flames or the wind.',
    'mega:530:1': 'Presses its arms and head into a streamlined cone and spins at high speed to destroy anything.',
    'mega:531:1': 'Anyone who touches the extra feelers sprouted at the base of its throat falls into a deep sleep.',
    'mega:569:1': 'Gigantamax energy thickens its toxic gas until it congeals into masses shaped like discarded toys.',
    'mega:658:1': 'Spins a giant shuriken at high speed to make it float, then hangs upside down to ambush foes.',
    'mega:718:5': 'Answering people\'s cries in an unprecedented crisis, Zygarde Mega Evolves to calm it with unmatched power.',
    'mega:740:1': 'Pulverizes reinforced concrete with a light swing of either fist, each clad in thick layers of ice.',
    'mega:823:1': 'The eight feathers on its back, called blade birds, launch off its body to attack foes on their own.',
    'mega:834:1': 'A Galar folktale tells of this Pokémon chewing up a mountain and using the rubble to stop a flood.',
    'mega:849:2': 'Out of control after its own poison reached its brain, it rampages and floods the land with toxic sweat.',
    'mega:861:1': 'Transforms its leg hair to deliver power-packed drill kicks that bore huge holes in Galar\'s terrain.',
    'mega:870:1': 'Takes on its ultimate battle formation, achieved only when the troopers and brass share total trust.',
    'mega:879:1': 'So much power is packed in its trunk that unleashing it would level mountains and reshape the land.',
    'mega:970:1': 'Its larger, detached petals orbit around it for defense while scattering poisonous fragments.',
    'mega:978:5': 'Uses Mega Evolution energy to make a dish to ride on, letting it move freely - even through the air.',
    # Regional / Alternate Forms (keyed by 'form:<dex>:<form>')
    'form:503:1': 'Hard of heart and deft of blade, this Hisuian form unleashes turbulent blows like pounding waves.',
    'form:671:4': 'A Florges adorned with white flowers can sync with every color\'s wavelength to draw out its power.',
    'form:898:1': 'It\'s said this Pokémon once picked up an entire forest - and every Pokémon inside - and moved it overnight.',
    'form:898:2': 'Legend says it saw the future and saved an entire forest\'s creatures from a meteorite strike.',
    # Base species whose every official entry is a single >115-char sentence
    'species:683':  'Its scent is so strong that unless a Trainer truly loves the smell, walking beside it is tough.',
    'species:826':  'Emits psychic energy to scan and study everything around it - even over six miles away.',
    'species:913':  'Constantly runs through shallow waters to train its legs, then competes to see who kicks most gracefully.',
    'species:922':  'First to leap into battle when its group is attacked, defeating foes with electric martial arts.',
    'species:939':  'Expanding and contracting its wobbly body makes its belly-button dynamo generate huge electricity.',
    'species:942':  'Always scowls to be taken seriously, yet even crying children burst out laughing at its face.',
    'species:944':  'Usually mellow, it sinks poison-soaked front teeth into anyone who angers it, paralyzing them.',
    'species:951':  'The more sunlight it bathes in, the more spicy chemicals it brews - and the spicier its moves get.',
    'species:981':  'With head and tail brain waves synced up, its psychic power is 10 times stronger than Girafarig\'s.',
    'species:995':  'Resembles a Pokémon from a dubious magazine described as a Tyranitar from a billion years ahead.',
    'species:1001': 'The grudge of a scribe punished for recording a king\'s evil deeds clad itself in dead leaves.',
    'species:1010': 'Many of its traits match a futuristic Virizion featured in a paranormal magazine.',
    'species:1012': 'A tea master\'s regrets after dying before perfecting his craft lingered in matcha and came alive.',
}

# Weighted keyword patterns for scoring wild, absurd, crazy, dark, silly, or fascinating entries
HIGH_WILD_TERMS = [
    (r'\b(soul|souls|spirit|spirits|afterlife|ghost|curse|cursed|curses|grudge|grudges|haunt|haunts|haunted)\b', 16),
    (r'\b(die|dies|died|death|dead|corpse|skull|skeleton|bones|grave|graveyard|mummy|mummies|tomb|coffin)\b', 16),
    (r'\b(vanish|vanished|missing|disappear|kidnap|lure|lures|hypnot|brainwash|possess|possessed|puppet)\b', 15),
    (r'\b(black hole|dimension|outer space|meteor|meteorite|galaxy|universe|time travel|warp space)\b', 16),
    (r'\b(blood|flesh|body fluids|internal organs|spine|vitality|life force|life energy|lifespan)\b', 16),
    (r'\b(swallow|swallows|devour|devours|strangle|strangles|drown|drowns|melt|melts|dissolve|dissolves|acid)\b', 13),
    (r'\b(explode|explodes|explosion|detonate|self-destruct|blasts?|vaporize|incinerate|ashes|raze|demolish)\b', 12),
    (r'\b(extinct|extinction|delicacy|eaten by|edible|tasty|delicious|roast|feast on|hunted)\b', 14),
    (r'\b(savage|vicious|ruthless|merciless|cruel|violent|terrifying|horrific|nightmare|scream|screaming|agony)\b', 13),
    (r'\b(steal|steals|stolen|rob|robs|plunder|snatch|snatches|ambush|stalks?|prey)\b', 10),
    (r'\b(poison|venom|toxic|paralyze|paralyzes|numbing|fatal|deadly|lethal)\b', 9),
    (r'\b(volcano|volcanic|earthquake|hurricane|tsunami|blizzard|lightning bolt|thunderbolt|tornado)\b', 9),
    (r'\b(folklore|myth|legend|rumor|whisper|whispered|forbid|forbidden|taboo|omen|misfortune|disaster)\b', 11),
    (r'\b(supercomputer|IQ|telepath|psychic power|mind|brain|illusion|hallucin|mirage)\b', 11),
    (r'\b(silly|clumsy|lazy|laziest|forget|forgets|bored|boredom|prank|mischief|mischievous|laugh|laughs|giggle)\b', 12),
    (r'\b(stench|stink|foul odor|smell|drool|slobber|belch|burp|snore|tantrum|jealous|sulk|argue|bicker|bully)\b', 12),
    (r'\b(pretend|pretends|disguise|mimic|imitate|decoy|trick|tricks|deceive|fool|fools|slap|headbutt)\b', 11),
    (r'\b(ancient|million|billion|thousand|centuries|eons|fossil|prehistoric)\b', 8),
    (r'\b(steel|iron|diamond|titanium|concrete|boulder|mountain|skyscraper|tank|ship|car|truck|elephant)\b', 10),
    (r'\b(Mach|mph|volts?|degrees?|tons?|pounds?|miles?|feet|hours?|seconds?)\b', 11),
]

BORING_PENALTIES = [
    (r'\bIt lives in (forests|mountains|caves|grasslands|the sea|water|lakes|rivers)\b', -8),
    (r'\bThis Pokémon is (very |quite )?(friendly|gentle|popular|rare|calm|docile)\b', -10),
    (r'\bIt is (very |quite )?(friendly|gentle|popular|rare|loved by|kind)\b', -8),
    (r'\bIt has a (gentle|kind|calm|friendly|docile) (nature|disposition|personality)\b', -8),
    (r'\bIt gets along well with\b', -6),
]

GAME_FLAVOR_BONUS = {
    'moon': 7, 'sun': 7, 'ultra_moon': 7, 'ultra_sun': 7,
    'legends_arceus': 8,
    'legends_za': 7,
    'scarlet': 5, 'violet': 5,
    'sword': 5, 'shield': 5,
    'silver': 4, 'gold': 4, 'crystal': 4,
    'emerald': 4, 'ruby': 3, 'sapphire': 3, 'firered': 4,
    'platinum': 4, 'black': 3, 'white': 3, 'black_2': 2, 'white_2': 2,
    'x': 3, 'y': 3, 'red': 2, 'yellow': 3,
}


def score_text_raw(text: str) -> float:
    sc = 0.0
    for pat, w in HIGH_WILD_TERMS:
        if re.search(pat, text, re.IGNORECASE):
            sc += w
    for pat, w in BORING_PENALTIES:
        if re.search(pat, text, re.IGNORECASE):
            sc += w
    # Extra points for concrete numbers (wild stats/physics!)
    nums = re.findall(r'\b\d[\d,\.]*\b', text)
    if nums:
        sc += min(14, 6 * len(nums))
    # Extra points for exclamation marks or quotes (vivid storytelling!)
    if '!' in text:
        sc += 5
    if '"' in text:
        sc += 4
    # Length sweet spot: rich detail without bloat
    if 75 <= len(text) <= 135:
        sc += 5
    elif len(text) < 55:
        sc -= 6
    return sc


def classify_vibe(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ('soul', 'spirit', 'dead', 'dies', 'died', 'death', 'skull', 'grave', 'mummy', 'curse', 'cursing', 'kidnap', 'vanish', 'missing', 'blood', 'corpse', 'drain', 'spine', 'agony', 'scream', 'nightmare', 'afterlife', 'split right open', 'rips through its skin', 'heartless', 'takes the lives', 'take the lives', 'supplant humanity', 'evil eye', 'malice')):
        return 'Unhinged Lore'
    if any(k in t for k in ('18,000', '5,000', '1,000', '1.8 million', '50 million', 'kilocalories', 'black hole', 'mach', 'mph', 'volts', 'degrees', 'tons', 'ton ', '880 lbs', '300 feet', 'nine miles', 'supercomputer', 'miles', 'continents', 'steel', 'diamond', 'elephant', 'outer space', 'meteor', 'skyscraper', 'vaporize', 'explosion', 'explode', '10 times')):
        return 'Absurd Physics'
    if any(k in t for k in ('lazy', 'forget', 'stagger', 'prank', 'stench', 'stink', 'drool', 'slap', 'silly', 'clumsy', 'bored', 'delicacy', 'argue', 'bicker', 'pretend', 'disguise', 'nap', 'asleep', 'hangry', 'snore', 'comfortable in there', 'stuck just one leg', 'good only at fighting', 'dislocated', 'soreness', 'irritated', 'necktie', 'leg hair', '31 cannons', 'incredibly long', 'moves about as much', 'crushing them', 'really hates', 'mercy in its heart', 'false eelektrik', 'overflow and spill', 'extremely busy', 'discarded toys', 'heating stove', 'rarely touches the ground', 'wool it had lost')):
        return 'Silly & Chaotic'
    return 'Fascinating Lore'


def _load_sources() -> tuple[dict[int, list[dict]], dict[str, dict], dict[str, dict]]:
    """Load base species entries (SQLite if available, else pokedex_entries_db.json) + all Form & Mega entries."""
    by_dex: dict[int, list[dict]] = defaultdict(list)
    db_json_data: dict = json.loads(DB_JSON.read_text(encoding='utf-8')) if DB_JSON.is_file() else {}

    db_path = Path(DEFAULT_DB_PATH)
    use_sqlite = db_path.is_file() and db_path.stat().st_size > 0
    if use_sqlite:
        con = sqlite3.connect(DEFAULT_DB_PATH)
        for dex_no, sp_nm, form_nm, gslug, gname, gen, txt, src in con.execute(
            'SELECT dex_number, species_name, form_name, game_slug, game_name, gen, entry_text, source FROM pokedex_entries'
        ):
            if not form_nm:
                by_dex[dex_no].append({
                    'dex_number': dex_no,
                    'species_name': sp_nm,
                    'form_name': form_nm,
                    'game_slug': gslug,
                    'game': gname,
                    'gen': gen,
                    'text': txt,
                    'source': src,
                })
        con.close()
    else:
        for d_s, sp_rec in db_json_data.get('species', {}).items():
            dex_no = int(sp_rec.get('dex_number') or d_s)
            sp_nm = sp_rec.get('species_name', '')
            for e in sp_rec.get('entries', []):
                by_dex[dex_no].append({
                    'dex_number': dex_no,
                    'species_name': sp_nm,
                    'form_name': '',
                    'game_slug': e['game_slug'],
                    'game': e['game'],
                    'gen': e['gen'],
                    'text': e['text'],
                    'source': e['source'],
                })

    forms_raw: dict[str, dict] = db_json_data.get('forms', {})
    megas_raw: dict[str, dict] = db_json_data.get('megas', {})
    return by_dex, forms_raw, megas_raw


def _resolve_nat_to_sid() -> dict[int, int]:
    """Resolve NatDex -> BB2 internal sid via ROM if present, else existing pokedex_entries.json."""
    if BB2_ROM.is_file():
        rom = ndspy.rom.NintendoDSRom.fromFile(str(BB2_ROM))
        lut = BB2Lookup(rom)
        _, nat_to_sid = build_sid_nat_dex_maps(lut, ROOT)
        return nat_to_sid
    if OUT_JSON.is_file():
        prev = json.loads(OUT_JSON.read_text(encoding='utf-8')).get('species', {})
        out = {int(k): int(v['rom_sid']) for k, v in prev.items() if 'rom_sid' in v}
        if len(out) == 1025:
            return out
    raise FileNotFoundError(f'Missing both {BB2_ROM} and existing rom_sid map in {OUT_JSON}')


def main() -> None:
    by_dex, forms_raw, megas_raw = _load_sources()
    nat_to_sid = _resolve_nat_to_sid()

    curated_species: dict[str, dict] = {}
    bank442_overrides: dict[str, str] = {}
    bank450_overrides: dict[str, str] = {}
    vibe_counts: dict[str, int] = defaultdict(int)
    game_counts: dict[str, int] = defaultdict(int)
    hof_hits = 0

    for dex_no in range(1, 1026):
        cands = by_dex.get(dex_no, [])
        if not cands:
            continue
        # Deduplicate identical normalized texts (keeping earliest/canonical game label)
        uniq_by_txt: dict[str, dict] = {}
        for c in sorted(cands, key=lambda x: (x['gen'], 0 if x['game_slug'] == 'lets_go_pikachu' else 1, x['game_slug'])):
            norm_t = re.sub(r'[^a-z0-9]+', '', c['text'].lower())
            if norm_t not in uniq_by_txt:
                uniq_by_txt[norm_t] = c

        chosen = None
        # 1. Check Hall-of-Fame hand-picked preferences first (preferring ones that fit cleanly in 3 DS lines)!
        if dex_no in HALL_OF_FAME:
            by_slug = {c['game_slug']: c for c in cands}
            fallback_hof = None
            for pref_slug in HALL_OF_FAME[dex_no]:
                if pref_slug in by_slug and by_slug[pref_slug]['text']:
                    _, mode = condense_to_ds_lines(by_slug[pref_slug]['text'])
                    if mode != 'fallback':
                        chosen = by_slug[pref_slug]
                        hof_hits += 1
                        break
                    if fallback_hof is None:
                        fallback_hof = by_slug[pref_slug]
            if chosen is None and fallback_hof is not None:
                # Try any clean-fit entry from this species first only if none of HoF fit cleanly?
                # Keep HoF choice if it has an explicit DS_TEXT_OVERRIDES; otherwise score all clean candidates!
                if f'species:{dex_no}' in DS_TEXT_OVERRIDES:
                    chosen = fallback_hof
                    hof_hits += 1

        # 2. Otherwise pick the highest-scoring wild/absurd/fascinating candidate that fits cleanly!
        if chosen is None:
            best_sc = -1e9
            for c in uniq_by_txt.values():
                if c['game_slug'] == 'bb2_base' and len(uniq_by_txt) > 1:
                    continue
                sc = score_text_raw(c['text']) + GAME_FLAVOR_BONUS.get(c['game_slug'], 0)
                _, mode = condense_to_ds_lines(c['text'])
                if mode == 'verbatim':
                    sc += 35.0
                elif mode in ('tightened', 'sentence_subset'):
                    sc += 28.0
                else:
                    sc -= 500.0
                if sc > best_sc:
                    best_sc = sc
                    chosen = c

        assert chosen is not None
        text_full = chosen['text']
        text_rom, fit_mode = condense_to_ds_lines(text_full)
        if fit_mode not in ('verbatim', 'tightened') and f'species:{dex_no}' in DS_TEXT_OVERRIDES:
            text_rom, fit_mode = condense_to_ds_lines(DS_TEXT_OVERRIDES[f'species:{dex_no}'])
        assert fit_mode != 'fallback', f'Base species #{dex_no} ({chosen["species_name"]}) hit fallback: {text_rom!r}'
        vibe = classify_vibe(text_full)
        vibe_counts[vibe] += 1
        game_counts[chosen['game']] += 1

        # Map NatDex -> exact BB2 internal sid -> bank 442 index (Gen 6-9 sids 710..1085 are NOT dex_no + 60!)
        rom_sid = nat_to_sid[dex_no]
        if 1 <= dex_no <= 649:
            b442_idx = dex_no
        else:
            b442_idx = rom_sid + 23

        assert str(b442_idx) not in bank442_overrides, f'Duplicate bank442_idx {b442_idx} for dex #{dex_no}'
        bank442_overrides[str(b442_idx)] = text_rom
        curated_species[str(dex_no)] = {
            'dex_number': dex_no,
            'rom_sid': rom_sid,
            'species_name': chosen['species_name'],
            'source_game': chosen['game'],
            'source_slug': chosen['game_slug'],
            'source_gen': chosen['gen'],
            'vibe': vibe,
            'text_full': text_full,
            'text_rom': text_rom,
            'bank442_idx': b442_idx,
        }

    # Curate all Regional & Alternate Form entries (bank 442 slots 1109..1270)
    curated_forms: dict[str, dict] = {}
    form_vibe_counts: dict[str, int] = defaultdict(int)
    form_hof_hits = 0

    for fkey, frec in sorted(forms_raw.items(), key=lambda kv: (kv[1]['bank442_idx'], kv[1]['dex_number'], kv[1]['form'])):
        cands = frec.get('entries', [])
        if not cands:
            continue
        uniq_by_txt: dict[str, dict] = {}
        for c in sorted(cands, key=lambda x: (x['gen'], 0 if x['game_slug'] == 'lets_go_pikachu' else 1, x['game_slug'])):
            norm_t = re.sub(r'[^a-z0-9]+', '', c['text'].lower())
            if norm_t not in uniq_by_txt:
                uniq_by_txt[norm_t] = c

        chosen = None
        if fkey in FORM_HALL_OF_FAME:
            by_slug = {c['game_slug']: c for c in cands}
            fallback_hof = None
            for pref_slug in FORM_HALL_OF_FAME[fkey]:
                if pref_slug in by_slug and by_slug[pref_slug]['text']:
                    _, mode = condense_to_ds_lines(by_slug[pref_slug]['text'])
                    if mode != 'fallback' or f'form:{fkey}' in DS_TEXT_OVERRIDES:
                        chosen = by_slug[pref_slug]
                        form_hof_hits += 1
                        break
                    if fallback_hof is None:
                        fallback_hof = by_slug[pref_slug]

        if chosen is None:
            best_sc = -1e9
            for c in uniq_by_txt.values():
                sc = score_text_raw(c['text']) + GAME_FLAVOR_BONUS.get(c['game_slug'], 0)
                _, mode = condense_to_ds_lines(c['text'])
                if mode == 'verbatim':
                    sc += 35.0
                elif mode in ('tightened', 'sentence_subset'):
                    sc += 28.0
                else:
                    sc -= 500.0
                if sc > best_sc:
                    best_sc = sc
                    chosen = c

        assert chosen is not None
        text_full = chosen['text']
        text_rom, fit_mode = condense_to_ds_lines(text_full)
        if fit_mode not in ('verbatim', 'tightened') and f'form:{fkey}' in DS_TEXT_OVERRIDES:
            text_rom, fit_mode = condense_to_ds_lines(DS_TEXT_OVERRIDES[f'form:{fkey}'])
        assert fit_mode != 'fallback', f'Form {fkey} hit fallback: {text_rom!r} (full: {text_full!r})'
        vibe = classify_vibe(text_full)
        form_vibe_counts[vibe] += 1

        b442_idx = int(frec['bank442_idx'])
        assert str(b442_idx) not in bank442_overrides, f'Duplicate bank442_idx {b442_idx} for form {fkey}'
        bank442_overrides[str(b442_idx)] = text_rom
        curated_forms[fkey] = {
            'dex_number': frec['dex_number'],
            'rom_sid': frec['rom_sid'],
            'form': frec['form'],
            'form_label': frec['form_label'],
            'species_name': frec['species_name'],
            'source_game': chosen['game'],
            'source_slug': chosen['game_slug'],
            'source_gen': chosen['gen'],
            'vibe': vibe,
            'text_full': text_full,
            'text_rom': text_rom,
            'bank442_idx': b442_idx,
        }

    # Curate all 130 Mega / Primal / Ultra / Gigantamax-Mega entries (bank 442 & 450 slots 1271..1400!)
    curated_megas: dict[str, dict] = {}
    mega_vibe_counts: dict[str, int] = defaultdict(int)
    mega_game_counts: dict[str, int] = defaultdict(int)
    mega_hof_hits = 0
    mega_c_entries: list[tuple[int, int, int, str]] = []  # (b442_idx, rom_sid, form, ds_label)

    for mega_slot, (mkey, mrec) in enumerate(
        sorted(megas_raw.items(), key=lambda kv: (kv[1]['dex_number'], kv[1]['form']))
    ):
        cands = mrec.get('entries', [])
        if not cands:
            continue
        uniq_by_txt: dict[str, dict] = {}
        for c in sorted(cands, key=lambda x: (x['gen'], 0 if x['game_slug'] == 'lets_go_pikachu' else 1, x['game_slug'])):
            norm_t = re.sub(r'[^a-z0-9]+', '', c['text'].lower())
            if norm_t not in uniq_by_txt:
                uniq_by_txt[norm_t] = c

        chosen = None
        if mkey in MEGA_HALL_OF_FAME:
            by_slug = {c['game_slug']: c for c in cands}
            for pref_slug in MEGA_HALL_OF_FAME[mkey]:
                if pref_slug in by_slug and by_slug[pref_slug]['text']:
                    chosen = by_slug[pref_slug]
                    mega_hof_hits += 1
                    break

        if chosen is None:
            best_sc = -1e9
            for c in uniq_by_txt.values():
                sc = score_text_raw(c['text']) + GAME_FLAVOR_BONUS.get(c['game_slug'], 0)
                _, mode = condense_to_ds_lines(c['text'])
                if mode == 'verbatim':
                    sc += 35.0
                elif mode in ('tightened', 'sentence_subset'):
                    sc += 28.0
                else:
                    sc -= 500.0
                if sc > best_sc:
                    best_sc = sc
                    chosen = c

        assert chosen is not None
        text_full = chosen['text']
        text_rom, fit_mode = condense_to_ds_lines(text_full)
        if fit_mode not in ('verbatim', 'tightened') and f'mega:{mkey}' in DS_TEXT_OVERRIDES:
            text_rom, fit_mode = condense_to_ds_lines(DS_TEXT_OVERRIDES[f'mega:{mkey}'])
        assert fit_mode != 'fallback', f'Mega {mkey} ({mrec["form_name"]}) hit fallback: {text_rom!r} (full: {text_full!r})'
        vibe = classify_vibe(text_full)
        mega_vibe_counts[vibe] += 1
        mega_game_counts[chosen['game']] += 1

        rom_sid = nat_to_sid[mrec['dex_number']]
        fm = int(mrec['form'])
        assert 0 < rom_sid < 2048 and 0 < fm < 16, f'Mega key out of 15-bit pack range: sid={rom_sid}, fm={fm}'
        b442_idx = 1271 + mega_slot
        ds_label = MEGA_DS_FORM_LABEL_OVERRIDES.get(mkey, mrec['form_name'])
        assert str(b442_idx) not in bank442_overrides, f'Duplicate bank442_idx {b442_idx} for Mega {mkey}'
        bank442_overrides[str(b442_idx)] = text_rom
        bank450_overrides[str(b442_idx)] = ds_label
        mega_c_entries.append((b442_idx, rom_sid, fm, ds_label))

        curated_megas[mkey] = {
            'dex_number': mrec['dex_number'],
            'rom_sid': rom_sid,
            'form': fm,
            'form_name': mrec['form_name'],
            'ds_form_label': ds_label,
            'source_game': chosen['game'],
            'source_slug': chosen['game_slug'],
            'source_gen': chosen['gen'],
            'vibe': vibe,
            'text_full': text_full,
            'text_rom': text_rom,
            'bank442_idx': b442_idx,
        }

    # Emit auto-generated C header nds/include/mega_dex_table.h (1:1 synced with bank 442/450 slots 1271..1400)
    hdr_lines = [
        '/* Auto-generated by tools/redux/curate_pokedex_entries.py — DO NOT EDIT BY HAND.',
        ' * Exact 1:1 mapping from (rom_sid << 4) | form -> a/0/0/2[442, 450] slot (1271 + idx).',
        ' */',
        '#ifndef BB2_MEGA_DEX_TABLE_H',
        '#define BB2_MEGA_DEX_TABLE_H',
        '',
        '#include <stdint.h>',
        '',
        '#define MEGA_DEX_BASE_MSG_ID  1271u',
        f'#define MEGA_DEX_COUNT        {len(mega_c_entries)}u',
        f'#define MEGA_DEX_MIN_BANK_CNT {1271 + len(mega_c_entries)}u',
        '',
        f'static const uint16_t kMegaDexEntries[{len(mega_c_entries)}] = {{',
    ]
    for i in range(0, len(mega_c_entries), 8):
        chunk = mega_c_entries[i:i + 8]
        vals = ', '.join(f'0x{((sid << 4) | fm):04X}u' for _, sid, fm, _ in chunk)
        hdr_lines.append(f'    {vals},')
    hdr_lines += [
        '};',
        '',
        '#endif /* BB2_MEGA_DEX_TABLE_H */',
        '',
    ]
    OUT_MEGA_HDR.write_text('\n'.join(hdr_lines), encoding='utf-8')

    # Verify all bank442 overrides strictly fit <= 3 lines and <= DS_MAX_LINE_PX exact pixels
    max_l, max_c, max_p = 0, 0, 0
    widest_entry = ('', '')
    for idx_s, tr in bank442_overrides.items():
        lines = tr.split('\n')
        assert len(lines) <= 3, f'Bank 442 idx {idx_s} exceeds 3 lines: {tr!r}'
        max_l = max(max_l, len(lines))
        for ln in lines:
            px = exact_px(ln)
            assert px <= DS_MAX_LINE_PX, f'Bank 442 idx {idx_s} line too wide ({px}px > {DS_MAX_LINE_PX}px): {ln!r}'
            if px > max_p:
                max_p = px
                widest_entry = (idx_s, ln)
            max_c = max(max_c, len(ln))

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps({
            'meta': {
                'total_curated': len(curated_species),
                'hall_of_fame_handpicked': hof_hits,
                'vibe_breakdown': dict(sorted(vibe_counts.items(), key=lambda x: -x[1])),
                'top_source_games': dict(sorted(game_counts.items(), key=lambda x: -x[1])[:15]),
                'total_forms_curated': len(curated_forms),
                'form_hall_of_fame_handpicked': form_hof_hits,
                'form_vibe_breakdown': dict(sorted(form_vibe_counts.items(), key=lambda x: -x[1])),
                'total_megas_curated': len(curated_megas),
                'mega_hall_of_fame_handpicked': mega_hof_hits,
                'mega_vibe_breakdown': dict(sorted(mega_vibe_counts.items(), key=lambda x: -x[1])),
                'mega_source_games': dict(sorted(mega_game_counts.items(), key=lambda x: -x[1])),
                'total_bank442_overrides': len(bank442_overrides),
                'total_bank450_overrides': len(bank450_overrides),
                'ds_box_max_lines': max_l,
                'ds_box_max_chars': max_c,
                'ds_box_max_px': max_p,
            },
            'species': curated_species,
            'forms': curated_forms,
            'megas': curated_megas,
            'bank442_overrides': bank442_overrides,
            'bank450_overrides': bank450_overrides,
        }, indent=2, ensure_ascii=False),
        encoding='utf-8',
    )
    print(f'=== Curated {len(curated_species)} base ({hof_hits} HoF) + {len(curated_forms)} forms ({form_hof_hits} HoF) + {len(curated_megas)} Megas ({mega_hof_hits} HoF) ===')
    print(f'  DS Box check: max_lines={max_l} (<=3), max_line_px={max_p}px (<={DS_MAX_LINE_PX}px, slot {widest_entry[0]}: {widest_entry[1]!r}), max_chars={max_c}')
    print(f'  Total ROM bank442 overrides: {len(bank442_overrides)} | bank450 overrides: {len(bank450_overrides)}')
    print(f'  Mega vibes: {dict(mega_vibe_counts)}')
    print(f'  Mega source games: {dict(sorted(mega_game_counts.items(), key=lambda x: -x[1]))}')
    print(f'  Wrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB) & {OUT_MEGA_HDR}')


if __name__ == '__main__':
    main()
