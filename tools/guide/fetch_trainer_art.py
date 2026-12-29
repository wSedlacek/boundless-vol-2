#!/usr/bin/env python3
"""Fetch and convert official 2D Game Freak / Ken Sugimori Trainer Artwork into compact WebP assets.

Downloads official full-body transparent 2D PNG character illustrations from open
HTTP 200 sources (Bulbagarden Archives, PokéWiki, and Poképédia — strictly 2D game
and official character illustrations, never 3D Pokémon Masters EX models), verifies
genuine high-resolution RGBA sources, trims excess transparent whitespace with
uniform padding, resizes to fit within 360x360 preserving aspect ratio, and encodes
crisp quality-90 RGBA WebP files under ``web/public/art/trainers/``.
"""

from __future__ import annotations

import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "web" / "public" / "art" / "trainers"
BULBA_UPLOAD_BASE = "https://archives.bulbagarden.net/media/upload"
POKEWIKI_IMG_BASE = "https://www.pokewiki.de/images"
POKEPEDIA_IMG_BASE = "https://www.pokepedia.fr/images"

MAX_DIMENSION = 360
TRIM_PADDING = 4
ALPHA_TRIM_THRESHOLD = 4
WEBP_QUALITY = 90
MIN_SOURCE_LONG_EDGE = 300
MIN_SOURCE_SHORT_EDGE = 100

USER_AGENT = "pokemon-unwritten-trainer-art-fetcher/2.0 (+https://github.com/wSedlacek/pokemon-unwritten)"


@dataclass(frozen=True)
class TrainerArtSpec:
    slug: str
    name: str
    title: str
    region: str
    accent: str
    url: str
    fallback_urls: tuple[str, ...] = ()
    extract_white_bg: bool = False
    exclude_rect: tuple[int, int, int, int] | None = None
    crop_box: tuple[int, int, int, int] | None = None


def _bulba(path: str) -> str:
    return f"{BULBA_UPLOAD_BASE}/{path}"


def _pokewiki(path: str) -> str:
    return f"{POKEWIKI_IMG_BASE}/{path}"


def _pokepedia(path: str) -> str:
    return f"{POKEPEDIA_IMG_BASE}/{path}"


# Official multi-region 2D Ken Sugimori / Game Freak character illustrations for the Strategy Guide.
TRAINER_ART_MANIFEST: tuple[TrainerArtSpec, ...] = (
    # Act I portraits
    TrainerArtSpec("elesa-bw1", "Elesa", "Nimbasa City Gym Leader", "Unova", "#eab308", _bulba("e/e9/Black_White_Elesa.png")),
    TrainerArtSpec("cheren-bw1", "Cheren", "Unova Rival", "Unova", "#64748b", _bulba("b/b8/Black_White_Cheren.png")),
    TrainerArtSpec("bianca-bw1", "Bianca", "Unova Rival", "Unova", "#f59e0b", _bulba("1/15/Black_White_Bianca.png")),
    TrainerArtSpec("ghetsis-bw1", "Ghetsis", "Team Plasma Leader", "Unova", "#15803d", _bulba("6/66/Black_White_Ghetsis.png")),
    TrainerArtSpec("n-bw1", "N", "Team Plasma King", "Unova", "#10b981", _bulba("9/9e/Black_White_N.png")),
    TrainerArtSpec("iris-bw1", "Iris", "Opelucid City Gym Leader", "Unova", "#d946ef", _bulba("e/eb/Black_White_Iris.png")),
    # Unova Gym Leaders (8)
    TrainerArtSpec("cheren", "Cheren", "Aspertia City Gym Leader", "Unova", "#64748b", _bulba("2/2b/Black_2_White_2_Cheren.png")),
    TrainerArtSpec("roxie", "Roxie", "Virbank City Gym Leader", "Unova", "#9333ea", _bulba("4/41/Black_2_White_2_Roxie.png")),
    TrainerArtSpec("burgh", "Burgh", "Castelia City Gym Leader", "Unova", "#65a30d", _bulba("a/ae/Black_White_Burgh.png")),
    TrainerArtSpec("elesa", "Elesa", "Nimbasa City Gym Leader", "Unova", "#eab308", _bulba("4/40/Black_2_White_2_Elesa.png")),
    TrainerArtSpec(
        "clay",
        "Clay",
        "Driftveil City Gym Leader",
        "Unova",
        "#b45309",
        _pokepedia("0/06/Bardane-NB.png"),
        fallback_urls=(_bulba("d/d0/Black_White_Clay.png"),),
    ),
    TrainerArtSpec("skyla", "Skyla", "Mistralton City Gym Leader", "Unova", "#0284c7", _bulba("8/80/Black_White_Skyla.png")),
    TrainerArtSpec(
        "drayden",
        "Drayden",
        "Opelucid City Gym Leader",
        "Unova",
        "#4f46e5",
        _bulba("7/7a/Black_White_Drayden.png"),
        fallback_urls=(_pokewiki("f/fd/Lysander_Artwork.png"),),
    ),
    TrainerArtSpec("marlon", "Marlon", "Humilau City Gym Leader", "Unova", "#0891b2", _bulba("e/e2/Black_2_White_2_Marlon.png")),
    # Unova Elite Four & Champion (5)
    TrainerArtSpec("shauntal", "Shauntal", "Unova Elite Four", "Unova", "#7e22ce", _bulba("b/bf/Black_White_Shauntal.png")),
    TrainerArtSpec("grimsley", "Grimsley", "Unova Elite Four", "Unova", "#3f3f46", _bulba("8/8c/Black_White_Grimsley.png")),
    TrainerArtSpec("caitlin", "Caitlin", "Unova Elite Four", "Unova", "#ec4899", _bulba("0/04/Black_White_Caitlin.png")),
    TrainerArtSpec("marshal", "Marshal", "Unova Elite Four", "Unova", "#ea580c", _bulba("1/18/Black_White_Marshal.png")),
    TrainerArtSpec("iris", "Iris", "Unova League Champion", "Unova", "#d946ef", _bulba("d/d0/Black_2_White_2_Iris.png")),
    # Unova Rivals, Plasma, Subway, Former Leaders & Legends (23)
    TrainerArtSpec("hugh", "Hugh", "Unova Rival", "Unova", "#2563eb", _bulba("8/81/Black_2_White_2_Hugh.png")),
    TrainerArtSpec("colress", "Colress", "Team Plasma Scientist", "Unova", "#0ea5e9", _bulba("9/98/Black_2_White_2_Colress.png")),
    TrainerArtSpec("ghetsis", "Ghetsis", "Team Plasma Leader", "Unova", "#15803d", _bulba("2/27/Black_2_White_2_Ghetsis.png")),
    TrainerArtSpec("n", "N", "Former Team Plasma King", "Unova", "#10b981", _bulba("6/6d/Black_2_White_2_N.png")),
    TrainerArtSpec("bianca", "Bianca", "Professor Juniper's Assistant", "Unova", "#f59e0b", _bulba("4/42/Black_2_White_2_Bianca.png")),
    TrainerArtSpec("alder", "Alder", "Former Unova Champion", "Unova", "#dc2626", _bulba("7/71/Black_White_Alder.png")),
    TrainerArtSpec("cynthia", "Cynthia", "Sinnoh League Champion", "Sinnoh", "#475569", _bulba("3/38/Diamond_Pearl_Cynthia.png")),
    TrainerArtSpec("benga", "Benga", "Black Tower & White Treehollow Boss", "Unova", "#f97316", _bulba("f/f1/Black_2_White_2_Benga.png")),
    TrainerArtSpec("hilda", "Hilda", "Unova Original Heroine", "Unova", "#e11d48", _bulba("6/6f/Black_White_Hilda.png")),
    TrainerArtSpec("hilbert", "Hilbert", "Unova Original Hero", "Unova", "#1d4ed8", _bulba("a/a4/Black_White_Hilbert.png")),
    TrainerArtSpec("rosa", "Rosa", "Unova Sequel Heroine", "Unova", "#e11d48", _bulba("f/f2/Black_2_White_2_Rosa.png")),
    TrainerArtSpec("nate", "Nate", "Unova Sequel Hero", "Unova", "#2563eb", _bulba("6/61/Black_2_White_2_Nate.png")),
    TrainerArtSpec("chili", "Chili", "Striaton Trio Fire Specialist", "Unova", "#ef4444", _bulba("f/ff/Black_White_Chili.png")),
    TrainerArtSpec("cilan", "Cilan", "Striaton Trio Grass Specialist", "Unova", "#22c55e", _bulba("f/fc/Black_White_Cilan.png")),
    TrainerArtSpec("cress", "Cress", "Striaton Trio Water Specialist", "Unova", "#3b82f6", _bulba("5/51/Black_White_Cress.png")),
    TrainerArtSpec(
        "lenora",
        "Lenora",
        "Nacrene City Museum Director",
        "Unova",
        "#a16207",
        _pokewiki("d/d1/Aloe_2.png"),
        fallback_urls=(_bulba("b/b8/Black_White_Lenora_2.png"),),
    ),
    TrainerArtSpec("brycen", "Brycen", "Icirrus Ice Master & Film Star", "Unova", "#06b6d4", _bulba("b/b5/Black_White_Brycen.png")),
    TrainerArtSpec("ingo", "Ingo", "Battle Subway Boss", "Unova", "#334155", _bulba("0/01/Black_White_Ingo.png")),
    TrainerArtSpec("emmet", "Emmet", "Battle Subway Boss", "Unova", "#64748b", _bulba("3/3b/Black_White_Emmet.png")),
    TrainerArtSpec(
        "zinzolin",
        "Zinzolin",
        "Neo Team Plasma Sage",
        "Unova",
        "#4338ca",
        _bulba("b/b7/Black_2_White_2_Zinzolin.png"),
        fallback_urls=(_pokewiki("0/08/Violaceus_Artwork.png"),),
    ),
    TrainerArtSpec(
        "shadow-triad",
        "Shadow Triad",
        "Team Plasma Ninja",
        "Unova",
        "#1e293b",
        _bulba("c/c9/Black_2_White_2_Shadow_Triad.png"),
        extract_white_bg=True,
        # Mask out the stray bottom-left pencil floor line on the 2012 Game Freak design sheet.
        exclude_rect=(0, 746, 236, 829),
    ),
    TrainerArtSpec("rood", "Rood", "Former Team Plasma Sage", "Unova", "#b91c1c", _pokewiki("f/f4/Rubius_Generationen.png")),
    TrainerArtSpec(
        "juniper",
        "Professor Juniper",
        "Unova Pokemon Professor",
        "Unova",
        "#16a34a",
        _bulba("c/c7/Black_White_Juniper.png"),
        fallback_urls=(_pokewiki("4/41/Professor_Esche_Artwork.png"),),
    ),
    # Johto Gym Leaders (8)
    TrainerArtSpec("falkner", "Falkner", "Violet City Gym Leader", "Johto", "#38bdf8", _bulba("e/e0/HeartGold_SoulSilver_Falkner.png")),
    TrainerArtSpec("bugsy", "Bugsy", "Azalea Town Gym Leader", "Johto", "#84cc16", _bulba("6/6b/HeartGold_SoulSilver_Bugsy.png")),
    TrainerArtSpec("whitney", "Whitney", "Goldenrod City Gym Leader", "Johto", "#f472b6", _bulba("e/e1/HeartGold_SoulSilver_Whitney.png")),
    TrainerArtSpec("morty", "Morty", "Ecruteak City Gym Leader", "Johto", "#6d28d9", _bulba("1/1c/HeartGold_SoulSilver_Morty.png")),
    TrainerArtSpec("chuck", "Chuck", "Cianwood City Gym Leader", "Johto", "#c2410c", _bulba("b/bd/HeartGold_SoulSilver_Chuck.png")),
    TrainerArtSpec("jasmine", "Jasmine", "Olivine City Gym Leader", "Johto", "#64748b", _bulba("b/b3/HeartGold_SoulSilver_Jasmine.png")),
    TrainerArtSpec("pryce", "Pryce", "Mahogany Town Gym Leader", "Johto", "#06b6d4", _bulba("0/02/HeartGold_SoulSilver_Pryce.png")),
    TrainerArtSpec("clair", "Clair", "Blackthorn City Gym Leader", "Johto", "#2563eb", _bulba("f/fe/HeartGold_SoulSilver_Clair.png")),
    # Johto Elite Four, Rivals, Heroes & Story Figures (12)
    TrainerArtSpec("will", "Will", "Indigo Plateau Elite Four", "Johto", "#c026d3", _bulba("8/80/HeartGold_SoulSilver_Will.png")),
    TrainerArtSpec("koga", "Koga", "Indigo Plateau Elite Four", "Johto", "#7c3aed", _bulba("f/fc/HeartGold_SoulSilver_Koga.png")),
    TrainerArtSpec("bruno", "Bruno", "Indigo Plateau Elite Four", "Johto", "#b91c1c", _bulba("1/1b/HeartGold_SoulSilver_Bruno.png")),
    TrainerArtSpec("karen", "Karen", "Indigo Plateau Elite Four", "Johto", "#334155", _bulba("4/4b/HeartGold_SoulSilver_Karen.png")),
    TrainerArtSpec("lance", "Lance", "Indigo Plateau Champion", "Johto", "#9f1239", _bulba("f/f5/HeartGold_SoulSilver_Lance.png")),
    TrainerArtSpec("silver", "Silver", "Johto Rival", "Johto", "#b91c1c", _bulba("a/a6/HeartGold_SoulSilver_Silver.png")),
    TrainerArtSpec("lyra", "Lyra", "Johto Friendly Rival", "Johto", "#e11d48", _bulba("2/25/HeartGold_SoulSilver_Lyra.png")),
    TrainerArtSpec("ethan", "Ethan", "Johto Hero", "Johto", "#dc2626", _bulba("c/c0/HeartGold_SoulSilver_Ethan.png")),
    TrainerArtSpec("kris", "Kris", "Johto Crystal Heroine", "Johto", "#0284c7", _bulba("e/e1/Crystal_Kris.png")),
    TrainerArtSpec("eusine", "Eusine", "Suicune Seeker", "Johto", "#7c3aed", _bulba("7/7a/HeartGold_SoulSilver_Eusine.png")),
    TrainerArtSpec("proton", "Proton", "Team Rocket Executive", "Johto", "#16a34a", _bulba("a/a9/HeartGold_SoulSilver_Proton.png")),
    TrainerArtSpec(
        "kimono-girl",
        "Kimono Girl",
        "Ecruteak Bell Tower Ritual Dancer",
        "Johto",
        "#db2777",
        _pokepedia("c/c3/Kimono-OA.png"),
        fallback_urls=(
            _bulba("1/14/Gold_Silver_Kimono_Girl.png"),
            _pokewiki("9/9d/Kimono-Girl_Artwork_GS.png"),
        ),
    ),
    # Kanto Icons, Gym Leaders & Legends (11)
    TrainerArtSpec("red", "Red", "Mt. Silver Living Legend", "Kanto", "#dc2626", _bulba("8/83/FireRed_LeafGreen_Red.png")),
    TrainerArtSpec("blue", "Blue", "Viridian City Gym Leader", "Kanto", "#1d4ed8", _bulba("8/84/HeartGold_SoulSilver_Blue.png")),
    TrainerArtSpec("brock", "Brock", "Pewter City Gym Leader", "Kanto", "#92400e", _bulba("7/7b/HeartGold_SoulSilver_Brock.png")),
    TrainerArtSpec("misty", "Misty", "Cerulean City Gym Leader", "Kanto", "#0ea5e9", _bulba("a/a2/HeartGold_SoulSilver_Misty.png")),
    TrainerArtSpec("lt-surge", "Lt. Surge", "Vermilion City Gym Leader", "Kanto", "#eab308", _bulba("8/8f/HeartGold_SoulSilver_Lt_Surge.png")),
    TrainerArtSpec("erika", "Erika", "Celadon City Gym Leader", "Kanto", "#16a34a", _bulba("4/4a/HeartGold_SoulSilver_Erika.png")),
    TrainerArtSpec("sabrina", "Sabrina", "Saffron City Gym Leader", "Kanto", "#c026d3", _bulba("6/65/HeartGold_SoulSilver_Sabrina.png")),
    TrainerArtSpec("blaine", "Blaine", "Cinnabar Island Gym Leader", "Kanto", "#ea580c", _bulba("2/22/HeartGold_SoulSilver_Blaine.png")),
    TrainerArtSpec("janine", "Janine", "Fuchsia City Gym Leader", "Kanto", "#9333ea", _bulba("9/9a/HeartGold_SoulSilver_Janine.png")),
    TrainerArtSpec("giovanni", "Giovanni", "Team Rocket Boss", "Kanto", "#334155", _bulba("0/0b/FireRed_LeafGreen_Giovanni.png")),
    TrainerArtSpec("oak", "Professor Oak", "Kanto Pokemon Professor", "Kanto", "#64748b", _bulba("3/30/FireRed_LeafGreen_Professor_Oak.png")),
    # Hoenn Cameos & Icons (5)
    TrainerArtSpec(
        "wattson",
        "Wattson",
        "Mauville City Gym Leader",
        "Hoenn",
        "#eab308",
        _bulba("a/a0/Omega_Ruby_Alpha_Sapphire_Wattson.png"),
        fallback_urls=(_pokewiki("7/7f/Walter_Artwork_ORAS.png"),),
    ),
    TrainerArtSpec("steven", "Steven", "Hoenn League Champion", "Hoenn", "#64748b", _bulba("3/3f/Omega_Ruby_Alpha_Sapphire_Steven.png")),
    TrainerArtSpec("wallace", "Wallace", "Sootopolis Master & Champion", "Hoenn", "#06b6d4", _bulba("e/e5/Omega_Ruby_Alpha_Sapphire_Wallace.png")),
    TrainerArtSpec("may", "May", "Hoenn Heroine", "Hoenn", "#ef4444", _bulba("a/a0/Omega_Ruby_Alpha_Sapphire_May.png")),
    TrainerArtSpec("brendan", "Brendan", "Hoenn Hero", "Hoenn", "#dc2626", _bulba("f/f1/Omega_Ruby_Alpha_Sapphire_Brendan.png")),
    # Sinnoh Leaders, Elite Four, Galactic & Heroes (19)
    TrainerArtSpec("dawn", "Dawn", "Twinleaf Town Trainer", "Sinnoh", "#ec4899", _bulba("6/6f/Platinum_Dawn.png")),
    TrainerArtSpec("lucas", "Lucas", "Sandgem Town Trainer", "Sinnoh", "#2563eb", _bulba("2/2f/Platinum_Lucas.png")),
    TrainerArtSpec("barry", "Barry", "Sinnoh Rival", "Sinnoh", "#f59e0b", _bulba("c/cb/Platinum_Barry.png")),
    TrainerArtSpec("roark", "Roark", "Oreburgh City Gym Leader", "Sinnoh", "#b45309", _bulba("8/86/Diamond_Pearl_Roark.png")),
    TrainerArtSpec("gardenia", "Gardenia", "Eterna City Gym Leader", "Sinnoh", "#16a34a", _bulba("e/e9/Diamond_Pearl_Gardenia.png")),
    TrainerArtSpec("fantina", "Fantina", "Hearthome City Gym Leader", "Sinnoh", "#9333ea", _bulba("e/ef/Diamond_Pearl_Fantina.png")),
    TrainerArtSpec("maylene", "Maylene", "Veilstone City Gym Leader", "Sinnoh", "#ea580c", _bulba("1/15/Diamond_Pearl_Maylene.png")),
    TrainerArtSpec("crasher-wake", "Crasher Wake", "Pastoria City Gym Leader", "Sinnoh", "#0284c7", _bulba("a/a1/Diamond_Pearl_Crasher_Wake.png")),
    TrainerArtSpec("byron", "Byron", "Canalave City Gym Leader", "Sinnoh", "#64748b", _bulba("2/25/Diamond_Pearl_Byron.png")),
    TrainerArtSpec("candice", "Candice", "Snowpoint City Gym Leader", "Sinnoh", "#06b6d4", _bulba("1/1a/Diamond_Pearl_Candice.png")),
    TrainerArtSpec("volkner", "Volkner", "Sunyshore City Gym Leader", "Sinnoh", "#eab308", _bulba("8/83/Diamond_Pearl_Volkner.png")),
    TrainerArtSpec("aaron", "Aaron", "Sinnoh Elite Four", "Sinnoh", "#65a30d", _bulba("b/bc/Diamond_Pearl_Aaron.png")),
    TrainerArtSpec("bertha", "Bertha", "Sinnoh Elite Four", "Sinnoh", "#ca8a04", _bulba("5/5e/Diamond_Pearl_Bertha.png")),
    TrainerArtSpec("flint", "Flint", "Sinnoh Elite Four", "Sinnoh", "#dc2626", _bulba("a/a8/Diamond_Pearl_Flint.png")),
    TrainerArtSpec("lucian", "Lucian", "Sinnoh Elite Four", "Sinnoh", "#a855f7", _bulba("e/e1/Diamond_Pearl_Lucian.png")),
    TrainerArtSpec("cyrus", "Cyrus", "Team Galactic Boss", "Sinnoh", "#4f46e5", _bulba("8/8a/Diamond_Pearl_Cyrus.png")),
    TrainerArtSpec("mars", "Mars", "Team Galactic Commander", "Sinnoh", "#e11d48", _bulba("c/ce/Diamond_Pearl_Mars.png")),
    TrainerArtSpec("jupiter", "Jupiter", "Team Galactic Commander", "Sinnoh", "#7c3aed", _bulba("d/d0/Diamond_Pearl_Jupiter.png")),
    TrainerArtSpec("saturn", "Saturn", "Team Galactic Commander", "Sinnoh", "#0891b2", _bulba("3/34/Diamond_Pearl_Saturn.png")),
    # Kalos Cameos, Team Flare & Legends (17)
    TrainerArtSpec(
        "valerie",
        "Valerie",
        "Laverre City Gym Leader",
        "Kalos",
        "#ec4899",
        _pokewiki("3/3f/Valerie.png"),
        fallback_urls=(_bulba("1/18/XY_Valerie.png"),),
    ),
    TrainerArtSpec("clemont", "Clemont", "Lumiose City Gym Leader", "Kalos", "#eab308", _bulba("d/d1/XY_Clemont.png")),
    TrainerArtSpec("korrina", "Korrina", "Shalour City Gym Leader", "Kalos", "#ea580c", _bulba("2/2b/XY_Korrina.png")),
    TrainerArtSpec("diantha", "Diantha", "Kalos League Champion", "Kalos", "#db2777", _bulba("e/ea/XY_Diantha.png")),
    TrainerArtSpec("calem", "Calem", "Kalos Hero", "Kalos", "#2563eb", _bulba("4/48/XY_Calem.png")),
    TrainerArtSpec("serena", "Serena", "Kalos Heroine", "Kalos", "#e11d48", _bulba("e/e1/XY_Serena.png")),
    TrainerArtSpec("trevor", "Trevor", "Kalos Rival", "Kalos", "#f97316", _bulba("d/d6/XY_Trevor.png")),
    TrainerArtSpec("shauna", "Shauna", "Kalos Rival", "Kalos", "#f472b6", _bulba("7/73/XY_Shauna.png")),
    TrainerArtSpec("tierno", "Tierno", "Kalos Rival", "Kalos", "#0ea5e9", _bulba("7/71/XY_Tierno.png")),
    TrainerArtSpec("lysandre", "Lysandre", "Team Flare Boss", "Kalos", "#dc2626", _bulba("c/c7/XY_Lysandre.png")),
    TrainerArtSpec(
        "xerosic",
        "Xerosic",
        "Team Flare Head Scientist",
        "Kalos",
        "#ea580c",
        _bulba("4/41/XY_Xerosic.png"),
        fallback_urls=(_pokewiki("a/a1/Xeros.png"),),
    ),
    TrainerArtSpec(
        "aliana",
        "Aliana",
        "Team Flare Admin",
        "Kalos",
        "#ef4444",
        _pokewiki("1/1c/Aliana.png"),
        fallback_urls=(_bulba("b/b0/XY_Aliana.png"),),
    ),
    TrainerArtSpec(
        "bryony",
        "Bryony",
        "Team Flare Admin",
        "Kalos",
        "#10b981",
        _pokewiki("5/5a/Begonia.png"),
        fallback_urls=(_bulba("e/ed/XY_Bryony.png"),),
    ),
    TrainerArtSpec(
        "mable",
        "Mable",
        "Team Flare Admin",
        "Kalos",
        "#3b82f6",
        _pokewiki("3/31/Calluna.png"),
        fallback_urls=(_bulba("f/f8/XY_Mable.png"),),
    ),
    TrainerArtSpec(
        "az",
        "AZ",
        "Ancient King of Kalos",
        "Kalos",
        "#6366f1",
        _pokewiki("e/e6/Azett.png"),
        fallback_urls=(_bulba("1/12/XY_AZ.png"),),
    ),
    TrainerArtSpec("sycamore", "Professor Sycamore", "Kalos Pokemon Professor", "Kalos", "#1d4ed8", _bulba("8/81/XY_Professor_Sycamore.png")),
    TrainerArtSpec("nita", "Nita", "Battle Maison Chatelaine", "Kalos", "#f59e0b", _bulba("7/75/XY_Nita.png")),
    # Alola Postgame Arc (4)
    TrainerArtSpec("guzma", "Guzma", "Team Skull Boss", "Alola", "#65a30d", _bulba("8/8a/Sun_Moon_Guzma.png")),
    TrainerArtSpec("plumeria", "Plumeria", "Team Skull Admin", "Alola", "#a855f7", _bulba("e/e3/Sun_Moon_Plumeria.png")),
    TrainerArtSpec("gladion", "Gladion", "Aether Foundation Rival", "Alola", "#475569", _bulba("2/27/Sun_Moon_Gladion.png")),
    TrainerArtSpec("lusamine", "Lusamine", "Aether Foundation President", "Alola", "#eab308", _bulba("4/4a/Sun_Moon_Lusamine.png")),
    # Galar & Paldea Cameos (3)
    TrainerArtSpec("nessa", "Nessa", "Hulbury Gym Leader", "Galar", "#0284c7", _bulba("0/0e/Sword_Shield_Nessa.png")),
    TrainerArtSpec("leon", "Leon", "Galar League Champion", "Galar", "#7c3aed", _bulba("0/0e/Sword_Shield_Leon.png")),
    TrainerArtSpec("iono", "Iono", "Levincia Gym Leader", "Paldea", "#ec4899", _bulba("0/00/Scarlet_Violet_Iono.png")),
    # Side-Character Mini-Bosses, Faction Grunts & Trainer Classes (15)
    TrainerArtSpec(
        "plasma-grunt-m",
        "Team Plasma Grunt",
        "Neo Team Plasma Operative",
        "Unova",
        "#1e293b",
        _bulba("1/10/Black_2_White_2_Team_Plasma_Male_Grunt.png"),
    ),
    TrainerArtSpec(
        "plasma-grunt-f",
        "Team Plasma Grunt",
        "Neo Team Plasma Operative",
        "Unova",
        "#334155",
        _bulba("a/ae/Black_2_White_2_Team_Plasma_Female_Grunt.png"),
    ),
    TrainerArtSpec(
        "worker",
        "Worker",
        "Industrial Complex Foreman Crew",
        "Unova",
        "#d97706",
        _bulba("d/db/XY_Worker_A.png"),
        fallback_urls=(_pokewiki("2/27/Arbeiter_Artwork_XY.png"),),
    ),
    TrainerArtSpec(
        "school-kid-m",
        "School Kid",
        "Alder's Dojo Pupil",
        "Unova",
        "#16a34a",
        _bulba("f/fe/ORAS_Schoolkid_M.png"),
        fallback_urls=(_pokewiki("4/45/Schulkind_m_Artwork_ORAS.png"),),
    ),
    TrainerArtSpec(
        "school-kid-f",
        "School Kid",
        "Alder's Dojo Pupil",
        "Unova",
        "#ec4899",
        _bulba("d/de/ORAS_Schoolkid_F.png"),
        fallback_urls=(_pokewiki("d/db/Schulkind_w_Artwork_ORAS.png"),),
    ),
    TrainerArtSpec(
        "biker",
        "Biker",
        "Route 5 Road Challenger",
        "Unova",
        "#ea580c",
        _bulba("0/09/XY_Punk_Guy.png"),
    ),
    TrainerArtSpec(
        "beauty",
        "Beauty",
        "Runway & Visiting Specialist",
        "Unova",
        "#db2777",
        _bulba("1/18/ORAS_Beauty.png"),
        fallback_urls=(_pokewiki("d/d8/Sch%C3%B6nheit_Artwork_ORAS.png"),),
    ),
    TrainerArtSpec(
        "galactic-grunt-m",
        "Team Galactic Grunt",
        "Sinnoh Multiverse Vanguard",
        "Sinnoh",
        "#4f46e5",
        _bulba("c/cd/Diamond_Pearl_Team_Galactic_Grunts.png"),
        # Clean 49px transparent vertical gap (x=608..656) separates Male (left) from Female (right).
        crop_box=(0, 0, 630, 1294),
    ),
    TrainerArtSpec(
        "rocket-grunt-m",
        "Team Rocket Grunt",
        "Johto Syndicate Intruder",
        "Johto",
        "#9333ea",
        _bulba("4/47/HeartGold_SoulSilver_Team_Rocket_Grunt.png"),
        # Clean 31px transparent vertical gap (x=573..603) separates Female (left) from Male (right).
        crop_box=(588, 0, 1280, 1254),
    ),
    TrainerArtSpec(
        "aether-employee-m",
        "Aether Foundation Employee",
        "Aether Paradise Task Force",
        "Alola",
        "#6d28d9",
        _bulba("6/6c/Sun_Moon_Aether_Foundation_Employees.png"),
    ),
    TrainerArtSpec(
        "gentleman",
        "Gentleman",
        "Distinguished League Veteran",
        "Unova",
        "#92400e",
        _bulba("c/c3/ORAS_Gentleman.png"),
        fallback_urls=(_pokewiki("5/5d/Gentleman_Artwork_ORAS.png"),),
    ),
    TrainerArtSpec(
        "ace-trainer-m",
        "Ace Trainer",
        "Elite Circuit Challenger",
        "Unova",
        "#2563eb",
        _pokewiki("a/a9/Ass-Trainer_Artwork_SoMo.png"),
        fallback_urls=(_bulba("a/a1/ORAS_Ace_Trainer_M.png"), _bulba("1/16/XY_Ace_Trainer_M.png")),
    ),
    TrainerArtSpec(
        "ace-trainer-f",
        "Ace Trainer",
        "Elite Circuit Challenger",
        "Unova",
        "#e11d48",
        _pokewiki("9/9d/Ass-Trainer_w_Artwork_SoMo.png"),
        fallback_urls=(_bulba("a/a0/ORAS_Ace_Trainer_F.png"), _bulba("6/6f/XY_Ace_Trainer_F.png")),
    ),
    TrainerArtSpec(
        "veteran-m",
        "Veteran",
        "Master-Class Circuit Trainer",
        "Unova",
        "#475569",
        _pokewiki("a/ad/Veteran_Artwork_SoMo.png"),
        fallback_urls=(_bulba("f/f2/XY_Veteran_M.png"),),
    ),
    TrainerArtSpec(
        "clerk-m",
        "Clerk",
        "Castelia Battle Company Staff",
        "Unova",
        "#0284c7",
        _bulba("3/3a/XY_Butler.png"),
    ),
)


def download_png(url: str, timeout: float = 30.0) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise ValueError(f"HTTP {response.status} for {url}")
                data = response.read()
                if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError(f"Payload from {url} is not a PNG")
                return data
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(0.6 * (attempt + 1))
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def extract_character_from_white_bg(
    img: Image.Image,
    exclude_rect: tuple[int, int, int, int] | None = None,
    white_threshold: int = 232,
) -> Image.Image:
    """Extract the largest 2D illustrated character from an opaque white-background sheet.

    Preserves enclosed interior white regions (hair, sclera, sleeves) by flood-filling
    the exterior from the image border around the largest non-white connected component,
    and softens anti-aliased edge pixels to eliminate white halos on dark surfaces.
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    def is_bg(x: int, y: int) -> bool:
        if exclude_rect is not None:
            ex0, ey0, ex1, ey1 = exclude_rect
            if ex0 <= x < ex1 and ey0 <= y < ey1:
                return True
        r, g, b, _ = px[x, y]
        return r >= white_threshold and g >= white_threshold and b >= white_threshold

    seen = [[False] * w for _ in range(h)]
    largest: list[tuple[int, int]] = []
    for y in range(h):
        for x in range(w):
            if seen[y][x] or is_bg(x, y):
                continue
            q = deque([(x, y)])
            seen[y][x] = True
            cells: list[tuple[int, int]] = []
            while q:
                cx, cy = q.popleft()
                cells.append((cx, cy))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and not is_bg(nx, ny):
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if len(cells) > len(largest):
                largest = cells

    if not largest:
        raise ValueError("No foreground character component found on white background")

    fg = [[False] * w for _ in range(h)]
    for x, y in largest:
        fg[y][x] = True

    exterior = [[False] * w for _ in range(h)]
    eq: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not fg[y][x] and not exterior[y][x]:
                exterior[y][x] = True
                eq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not fg[y][x] and not exterior[y][x]:
                exterior[y][x] = True
                eq.append((x, y))
    while eq:
        cx, cy = eq.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h and not exterior[ny][nx] and not fg[ny][nx]:
                exterior[ny][nx] = True
                eq.append((nx, ny))

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if exterior[y][x]:
                continue
            r, g, b, _ = px[x, y]
            touches_ext = any(
                0 <= x + dx < w and 0 <= y + dy < h and exterior[y + dy][x + dx]
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1))
            )
            if touches_ext:
                lum = (r + g + b) / 3.0
                if lum > 160:
                    alpha_val = max(0, min(255, int((255.0 - lum) / (255.0 - 160.0) * 255.0)))
                    opx[x, y] = (int(r * 0.45), int(g * 0.45), int(b * 0.45), alpha_val)
                else:
                    opx[x, y] = (r, g, b, 255)
            else:
                opx[x, y] = (r, g, b, 255)
    return out


def trim_and_encode_webp(
    png_bytes: bytes,
    dest: Path,
    max_dim: int = MAX_DIMENSION,
    padding: int = TRIM_PADDING,
    quality: int = WEBP_QUALITY,
    extract_white_bg: bool = False,
    exclude_rect: tuple[int, int, int, int] | None = None,
    crop_box: tuple[int, int, int, int] | None = None,
) -> tuple[int, int, int, int]:
    """Verify high-res RGBA source, trim transparent margins, resize, and save WebP.

    Returns ``(src_width, src_height, out_width, out_height)``.
    """
    with Image.open(BytesIO(png_bytes)) as img:
        if crop_box is not None:
            img = img.crop(crop_box)
        src_w, src_h = img.size
        if max(src_w, src_h) < MIN_SOURCE_LONG_EDGE or min(src_w, src_h) < MIN_SOURCE_SHORT_EDGE:
            raise ValueError(
                f"Source artwork too small ({src_w}x{src_h}); expected genuine high-res character art"
            )

        if extract_white_bg:
            rgba = extract_character_from_white_bg(img, exclude_rect=exclude_rect)
        else:
            has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
            if not has_alpha:
                raise ValueError(f"Source artwork has no alpha channel (mode={img.mode})")
            rgba = img.convert("RGBA")

        alpha = rgba.getchannel("A")
        alpha_min, alpha_max = alpha.getextrema()
        if alpha_min >= 250 or alpha_max == 0:
            raise ValueError(
                f"Source artwork is not transparent character art (alpha range={alpha_min}..{alpha_max})"
            )

        mask = alpha.point(lambda a: 255 if a > ALPHA_TRIM_THRESHOLD else 0)
        bbox = mask.getbbox()
        if bbox is None:
            raise ValueError("Source artwork has empty alpha bounding box")

        cropped = rgba.crop(bbox)
        inner_limit = max(16, max_dim - 2 * padding)
        cropped.thumbnail((inner_limit, inner_limit), Image.Resampling.LANCZOS)

        cw, ch = cropped.size
        out_w = cw + 2 * padding
        out_h = ch + 2 * padding
        canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        canvas.paste(cropped, (padding, padding), cropped)

        tmp_path = dest.with_suffix(".tmp.webp")
        canvas.save(tmp_path, format="WEBP", quality=quality, method=6, exact=False)
        tmp_path.replace(dest)

    # Verify the generated WebP is valid, non-empty RGBA.
    if not dest.exists() or dest.stat().st_size == 0:
        raise RuntimeError(f"Generated WebP is empty: {dest}")
    with Image.open(dest) as verified:
        if verified.format != "WEBP":
            raise RuntimeError(f"Unexpected output format {verified.format} for {dest}")
        ver_rgba = verified.convert("RGBA")
        if ver_rgba.size != (out_w, out_h):
            raise RuntimeError(f"Dimension mismatch for {dest}: {ver_rgba.size} != {(out_w, out_h)}")
        v_min, v_max = ver_rgba.getchannel("A").getextrema()
        if v_min > 5 or v_max < 200:
            raise RuntimeError(f"Unexpected WebP alpha extrema {v_min}..{v_max} for {dest}")

    return src_w, src_h, out_w, out_h


def fetch_one(
    spec: TrainerArtSpec,
    out_dir: Path,
    max_dim: int,
    padding: int,
    quality: int,
    force: bool,
) -> dict[str, object]:
    dest = out_dir / f"{spec.slug}.webp"
    if dest.exists() and dest.stat().st_size > 0 and not force:
        with Image.open(dest) as existing:
            out_w, out_h = existing.size
        return {
            "slug": spec.slug,
            "name": spec.name,
            "title": spec.title,
            "region": spec.region,
            "accent": spec.accent,
            "width": out_w,
            "height": out_h,
            "bytes": dest.stat().st_size,
            "fetched": False,
        }

    candidate_urls = (spec.url, *spec.fallback_urls)
    last_error: Exception | None = None
    dims: tuple[int, int, int, int] | None = None
    for candidate_url in candidate_urls:
        try:
            png_bytes = download_png(candidate_url)
            dims = trim_and_encode_webp(
                png_bytes,
                dest,
                max_dim=max_dim,
                padding=padding,
                quality=quality,
                extract_white_bg=spec.extract_white_bg,
                exclude_rect=spec.exclude_rect,
                crop_box=spec.crop_box,
            )
            break
        except Exception as exc:
            last_error = exc
    if dims is None:
        raise RuntimeError(f"All candidate URLs failed for {spec.slug}: {last_error}")

    src_w, src_h, out_w, out_h = dims
    return {
        "slug": spec.slug,
        "name": spec.name,
        "title": spec.title,
        "region": spec.region,
        "accent": spec.accent,
        "src_width": src_w,
        "src_height": src_h,
        "width": out_w,
        "height": out_h,
        "bytes": dest.stat().st_size,
        "fetched": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for trainer WebP portraits",
    )
    parser.add_argument(
        "--max-dim",
        type=int,
        default=MAX_DIMENSION,
        help="Maximum width/height in pixels (including padding)",
    )
    parser.add_argument(
        "--padding",
        type=int,
        default=TRIM_PADDING,
        help="Uniform transparent padding in pixels after trim",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=WEBP_QUALITY,
        help="Lossy WebP quality (1-100)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Concurrent download workers",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download and re-encode existing WebP files",
    )
    parser.add_argument(
        "--only",
        type=str,
        default="",
        help="Optional comma-separated list of trainer slugs to fetch",
    )
    parser.add_argument(
        "--print-json",
        action="store_true",
        help="Print generated manifest dimensions as JSON",
    )
    args = parser.parse_args(argv)

    selected_specs = TRAINER_ART_MANIFEST
    if args.only.strip():
        wanted = {slug.strip() for slug in args.only.split(",") if slug.strip()}
        known = {spec.slug for spec in TRAINER_ART_MANIFEST}
        unknown = sorted(wanted - known)
        if unknown:
            print(f"ERROR unknown --only slugs: {', '.join(unknown)}", file=sys.stderr)
            return 2
        selected_specs = tuple(spec for spec in TRAINER_ART_MANIFEST if spec.slug in wanted)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Fetching {len(selected_specs)} official 2D trainer portraits -> {args.out_dir}")

    results: list[dict[str, object]] = []
    errors: list[tuple[str, Exception]] = []

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        future_map = {
            pool.submit(
                fetch_one,
                spec,
                args.out_dir,
                args.max_dim,
                args.padding,
                args.quality,
                args.force,
            ): spec.slug
            for spec in selected_specs
        }
        for future in as_completed(future_map):
            slug = future_map[future]
            try:
                results.append(future.result())
            except Exception as exc:
                errors.append((slug, exc))

    if errors:
        for slug, exc in sorted(errors):
            print(f"ERROR {slug}: {exc}", file=sys.stderr)
        return 1

    order = {spec.slug: idx for idx, spec in enumerate(TRAINER_ART_MANIFEST)}
    results.sort(key=lambda item: order[str(item["slug"])])

    total_bytes = sum(int(item["bytes"]) for item in results)
    fetched_count = sum(1 for item in results if item["fetched"])

    for item in results:
        status = "saved" if item["fetched"] else "cached"
        size_kb = int(item["bytes"]) / 1024.0
        dims = f"{item['width']}x{item['height']}"
        src_info = (
            f" (from {item['src_width']}x{item['src_height']})"
            if "src_width" in item
            else ""
        )
        print(f"  [{status:6s}] {item['slug']:12s} {dims:>9s}  {size_kb:5.1f} KB{src_info}")

    print(
        f"Done: {len(results)} portraits ({fetched_count} newly fetched), "
        f"total {total_bytes / 1024:.1f} KB ({total_bytes / (1024 * 1024):.2f} MB)"
    )

    if args.print_json:
        print(json.dumps(results, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
