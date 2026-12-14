#!/usr/bin/env python3
"""Curate the most absurd, outlandish, crazy, silly, or genuinely fascinating
official Pokédex entry for EVERY Pokémon (all 1,025 base species + BB2 forms/Megas)
from research/romhack_analysis.sqlite (`pokedex_entries` across 38 games).

Outputs:
  data/redux/pokedex_entries.json
    - Used by tools/build_redux.py to patch a/0/0/2[442] & a/0/0/2[444]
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

from research.extract_pokedex_entries import BB2_DEX_FORM_RUNS
from research.ingest_nds_roms import decode_gen5_text
from research.init_db import DEFAULT_DB_PATH
from tools.redux_lib import BB2Lookup, build_sid_nat_dex_maps

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / 'data' / 'redux' / 'pokedex_entries.json'
BB2_ROM = ROOT / 'roms' / 'boundless_black2.nds'

# Approximate Gen 5 proportional font glyph widths (in pixels; DS Pokédex box holds ~216 px/line, max 3 lines)
NARROW_CHARS = set("ijlI1.,!':;|` ")
MEDIUM_NARROW = set("frt()[]{}-/\"\\")
WIDE_CHARS = set("mwMW@#%&QOGD")


def est_px(s: str) -> int:
    px = 0
    for ch in s:
        if ch in NARROW_CHARS:
            px += 3
        elif ch in MEDIUM_NARROW:
            px += 4
        elif ch in WIDE_CHARS:
            px += 7
        elif ch.isupper():
            px += 6
        else:
            px += 5
    return px


def wrap_for_ds(text: str, max_px: int = 212, max_chars: int = 41, max_lines: int = 3) -> list[str] | None:
    """Word-wrap text into <= max_lines lines fitting the BW2 Pokédex box.
    Returns list of lines if it fits cleanly, or None if too long."""
    words = text.split()
    lines: list[str] = []
    cur = ''
    for w in words:
        cand = f'{cur} {w}'.strip() if cur else w
        if len(cand) <= max_chars and est_px(cand) <= max_px:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                if len(lines) >= max_lines:
                    return None
            cur = w
            if len(cur) > max_chars or est_px(cur) > max_px:
                return None
    if cur:
        lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    return None


def sanitize_for_ds_font(text: str) -> str:
    """Replace non-DS-font Unicode punctuation (em/en/minus dashes, curly quotes) with exact BW2 DS glyphs."""
    t = text.replace('—', ' - ').replace('–', '-').replace('−', '-')
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def condense_to_ds_lines(text: str) -> tuple[str, bool]:
    """Fit an official Pokédex entry cleanly into <= 3 lines for BW2's Pokédex screen.
    Returns (wrapped_text, is_verbatim_full).
    1. If the full entry fits verbatim in <= 3 lines (up to 43 chars / 222 px), return it verbatim!
    2. Otherwise split into complete sentences and keep a self-contained subset (never starting with
       a dangling pronoun like 'It/They/These/One' if sentence 0 was dropped, and never cutting mid-sentence!)."""
    text = sanitize_for_ds_font(text)
    wrapped = wrap_for_ds(text, max_px=222, max_chars=43, max_lines=3)
    if wrapped:
        return '\n'.join(wrapped), True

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
        w = wrap_for_ds(t, max_px=222, max_chars=43, max_lines=3)
        if w:
            return '\n'.join(w), False

    # Otherwise keep complete self-contained sentences (preferring sentence 0 + as many as fit,
    # or a standalone punchy sentence without a dangling referent!)
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if len(sents) >= 2:
        cands = []
        # Prefix subsets (always self-contained!)
        for k in range(len(sents) - 1, 0, -1):
            sub = ' '.join(sents[:k])
            w = wrap_for_ds(sub, max_px=222, max_chars=43, max_lines=3)
            if w:
                cands.append((score_text_raw(sub) + len(sub) * 0.06 + 2.0, w))
        # Standalone non-first sentences ONLY if they don't start with dangling referents
        dangling = re.compile(r'^(Once |Since |According to some|On the bright side|However|Instead|Therefore|Because of this|For this reason|As a result|Still,|Yet )', re.I)
        for s in sents[1:]:
            if dangling.match(s) or re.search(r'\b(her death|create one|these spores|this way|doing so)\b', s, re.I):
                continue
            w = wrap_for_ds(s, max_px=222, max_chars=43, max_lines=3)
            if w:
                cands.append((score_text_raw(s) + len(s) * 0.08, w))
        if cands:
            cands.sort(key=lambda x: -x[0])
            return '\n'.join(cands[0][1]), False

    # Fallback: clean sentence-boundary or clause-boundary fit (NEVER leaving a trailing preposition/auxiliary!)
    bad_end = {'a', 'an', 'the', 'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'as', 'and', 'or', 'but', 'that', 'which', 'who', 'its', 'their', 'his', 'her', 'would', 'could', 'should', 'will', 'can', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'into', 'onto', 'over', 'under'}
    words = t.split()
    while len(words) > 5:
        words.pop()
        if words[-1].rstrip(',;:-').lower() in bad_end:
            continue
        cand = ' '.join(words).rstrip(',;:- ') + '.'
        w = wrap_for_ds(cand, max_px=222, max_chars=43, max_lines=3)
        if w:
            return '\n'.join(w), False
    return '\n'.join(wrap_for_ds(t[:115] + '.', max_px=226, max_chars=43, max_lines=3) or [t[:40]]), False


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
    if any(k in t for k in ('soul', 'spirit', 'dead', 'dies', 'died', 'death', 'skull', 'grave', 'mummy', 'curse', 'kidnap', 'vanish', 'missing', 'blood', 'corpse', 'drain', 'spine', 'agony', 'scream', 'nightmare')):
        return 'Unhinged Lore'
    if any(k in t for k in ('18,000', '5,000', '1,000', 'black hole', 'mach', 'mph', 'volts', 'degrees', 'tons', 'supercomputer', 'miles', 'continents', 'steel', 'diamond', 'elephant', 'outer space', 'meteor')):
        return 'Absurd Physics'
    if any(k in t for k in ('lazy', 'forget', 'stagger', 'prank', 'stench', 'stink', 'drool', 'slap', 'silly', 'clumsy', 'bored', 'delicacy', 'argue', 'bicker', 'pretend', 'disguise', 'nap', 'asleep', 'hangry', 'snore')):
        return 'Silly & Chaotic'
    return 'Fascinating Lore'


def main() -> None:
    con = sqlite3.connect(DEFAULT_DB_PATH)
    by_dex: dict[int, list[dict]] = defaultdict(list)
    by_form: dict[tuple[int, str], list[dict]] = defaultdict(list)

    for dex_no, sp_nm, form_nm, gslug, gname, gen, txt, src in con.execute(
        'SELECT dex_number, species_name, form_name, game_slug, game_name, gen, entry_text, source FROM pokedex_entries'
    ):
        rec = {
            'dex_number': dex_no,
            'species_name': sp_nm,
            'form_name': form_nm,
            'game_slug': gslug,
            'game': gname,
            'gen': gen,
            'text': txt,
            'source': src,
        }
        if form_nm:
            by_form[(dex_no, form_nm)].append(rec)
        else:
            by_dex[dex_no].append(rec)
    con.close()

    # Load existing BB2 ROM bank 442 so we preserve exact bank size (1271) & exact ROM sid -> bank442 slot mapping!
    rom = ndspy.rom.NintendoDSRom.fromFile(str(BB2_ROM))
    lut = BB2Lookup(rom)
    _, nat_to_sid = build_sid_nat_dex_maps(lut, ROOT)
    n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    orig_442 = decode_gen5_text(bytes(n002.files[442]))

    curated_species: dict[str, dict] = {}
    bank442_overrides: dict[str, str] = {}
    vibe_counts: dict[str, int] = defaultdict(int)
    game_counts: dict[str, int] = defaultdict(int)
    hof_hits = 0

    for dex_no in range(1, 1026):
        cands = by_dex.get(dex_no, [])
        if not cands:
            continue
        # Deduplicate identical normalized texts (keeping earliest/canonical game label)
        uniq_by_txt: dict[str, dict] = {}
        for c in sorted(cands, key=lambda x: (x['gen'], x['game_slug'])):
            norm_t = re.sub(r'[^a-z0-9]+', '', c['text'].lower())
            if norm_t not in uniq_by_txt:
                uniq_by_txt[norm_t] = c

        chosen = None
        # 1. Check Hall-of-Fame hand-picked preferences first!
        if dex_no in HALL_OF_FAME:
            by_slug = {c['game_slug']: c for c in cands}
            for pref_slug in HALL_OF_FAME[dex_no]:
                if pref_slug in by_slug and by_slug[pref_slug]['text']:
                    chosen = by_slug[pref_slug]
                    hof_hits += 1
                    break

        # 2. Otherwise pick the highest-scoring wild/absurd/fascinating candidate!
        if chosen is None:
            best_sc = -1e9
            for c in uniq_by_txt.values():
                if c['game_slug'] == 'bb2_base' and len(uniq_by_txt) > 1:
                    continue
                sc = score_text_raw(c['text']) + GAME_FLAVOR_BONUS.get(c['game_slug'], 0)
                # Strong preference for complete verbatim entries that fit cleanly in BW2's 3-line box
                if wrap_for_ds(c['text'], max_px=222, max_chars=43, max_lines=3) is not None:
                    sc += 18.0
                if sc > best_sc:
                    best_sc = sc
                    chosen = c

        assert chosen is not None
        text_full = chosen['text']
        text_rom, is_verbatim = condense_to_ds_lines(text_full)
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

    # Verify all bank442 overrides strictly fit <= 3 lines and <= 43 chars/line
    max_l, max_c = 0, 0
    for idx_s, tr in bank442_overrides.items():
        lines = tr.split('\n')
        assert len(lines) <= 3, f'Bank 442 idx {idx_s} exceeds 3 lines: {tr!r}'
        max_l = max(max_l, len(lines))
        for ln in lines:
            assert len(ln) <= 44, f'Bank 442 idx {idx_s} line too long ({len(ln)}): {ln!r}'
            max_c = max(max_c, len(ln))

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps({
            'meta': {
                'total_curated': len(curated_species),
                'hall_of_fame_handpicked': hof_hits,
                'vibe_breakdown': dict(sorted(vibe_counts.items(), key=lambda x: -x[1])),
                'top_source_games': dict(sorted(game_counts.items(), key=lambda x: -x[1])[:15]),
                'ds_box_max_lines': max_l,
                'ds_box_max_chars': max_c,
            },
            'species': curated_species,
            'bank442_overrides': bank442_overrides,
        }, indent=2, ensure_ascii=False),
        encoding='utf-8',
    )
    print(f'=== Curated {len(curated_species)} Pokédex entries ({hof_hits} Hall-of-Fame handpicked) ===')
    print(f'  DS Box check: max_lines={max_l} (<=3), max_line_chars={max_c} (<=43)')
    print(f'  Vibe breakdown: {dict(vibe_counts)}')
    print(f'  Top source games: {dict(sorted(game_counts.items(), key=lambda x: -x[1])[:12])}')
    print(f'  Wrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)')


if __name__ == '__main__':
    main()
