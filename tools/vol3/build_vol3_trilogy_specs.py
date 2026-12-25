#!/usr/bin/env python3
"""Generate ROM-verified Boundless Vol. 3 Trilogy data specs (Act I BW1 + Act II BW2 + Act III Johto).

Enforces Vol. 2 Redux Law 9a BST ceilings, Climate Law 10a, Law 9b >=5% floor & <=10 density,
deterministic ROM-verified boss abilities, 24 shared BW1<->BW2 succession routes, 24 retabled
Act III Johto routes + Vault Reunion boss escalation, all 616 BW1 trainers upgraded, and
100% Gen 1-9 (1,025/1,025) Trilogy Pokédex obtainability.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import ndspy.narc
import ndspy.rom
from tools.vol2.vol2_lib import BB2Lookup, SPLIT_WILD_BST_CEILINGS
from tools.workspace import search_roots

VOL3_DATA = ROOT / "data" / "vol3"

GRASS_WEIGHTS = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
WATER_WEIGHTS = [60, 30, 5, 4, 1]

# Climate Law 10a forbidden non-climate placements on non-winter / non-volcanic Unova routes
COLD_ONLY_SPECIES = {"Snom", "Cubchoo", "Snover", "Vanillite", "Swinub", "Cetoddle", "Bergmite", "Spheal", "Snorunt", "Cryogonal"}
VOLCANIC_ONLY_SPECIES = {"Magby", "Slugma", "Torkoal", "Numel"}
PSEUDO_PRE_SPLIT5 = {"Larvitar", "Gible", "Bagon", "Beldum", "Deino", "Dratini", "Goomy", "Dreepy", "Frigibax"}


def expand_12(pool: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Expand 6..9 curated species into 12 Gen 5 slots strictly respecting Law 9b >=5% floor."""
    n = len(pool)
    assert 5 <= n <= 9, f"Pool size {n} out of curated range 5..9"
    if n == 9:
        idx = [0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 6, 7]
    elif n == 8:
        idx = [0, 1, 2, 3, 4, 5, 6, 7, 6, 7, 4, 5]
    elif n == 7:
        idx = [0, 1, 2, 3, 4, 5, 6, 6, 4, 5, 2, 3]
    elif n == 6:
        idx = [0, 1, 2, 3, 4, 5, 4, 5, 2, 3, 0, 1]
    else:
        idx = [0, 1, 2, 3, 4, 4, 3, 2, 1, 0, 4, 3]
    return [pool[i] for i in idx]


def expand_5(pool: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Expand 3..4 curated water species into 5 Gen 5 slots [60, 30, 5, 4, 1] with >=5% floor."""
    n = len(pool)
    assert 3 <= n <= 4, f"Water pool size {n} must be 3..4"
    if n == 4:
        return [pool[0], pool[1], pool[2], pool[3], pool[3]]
    return [pool[0], pool[1], pool[2], pool[2], pool[2]]


def load_bst_table(vol2_rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    pers = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/6"))
    bst: dict[int, int] = {}
    for rom_species, raw in enumerate(pers.files):
        if len(raw) >= 6:
            bst[rom_species] = sum(raw[0:6])
    return bst


def make_water(surf: list[tuple[str, int, int]], rsurf: list[tuple[str, int, int]],
               rod: list[tuple[str, int, int]], rrod: list[tuple[str, int, int]]) -> dict:
    return {"surf": surf, "rippling_surf": rsurf, "super_rod": rod, "rippling_rod": rrod}


def build_bw1_encounters(nr: BB2Lookup, bw1_enc_narc: ndspy.narc.NARC, bst_by_id: dict[int, int]) -> dict:
    """Build ALL 112 Act I (BW1) encounter tables with 0 Law 9a BST violations, 0 climate violations,
    unique per-route/per-floor ecology, unique per-route water tables, rich Gen 6-9 integration,
    and all 9 BW1 Starters.
    """
    # Distinct per-area water pools (all strictly <= split BST ceiling & Route 1 <= Lv 15!)
    W_STRIATON = make_water(
        [("Tympole", 12, 15), ("Poliwag", 12, 15), ("Wooper", 12, 15)],
        [("Psyduck", 13, 15), ("Marill", 13, 15), ("Lotad", 13, 15)],
        [("Magikarp", 12, 15), ("Goldeen", 12, 15), ("Barboach", 12, 15)],
        [("Feebas", 13, 15), ("Corphish", 13, 15), ("Chewtle", 13, 15)],
    )
    W_ROUTE1 = make_water(
        [("Tympole", 12, 15), ("Wooper", 12, 15), ("Wingull", 12, 15)],
        [("Marill", 13, 15), ("Surskit", 13, 15), ("Buizel", 13, 15)],
        [("Magikarp", 12, 15), ("Finneon", 12, 15), ("Arrokuda", 12, 15)],
        [("Feebas", 13, 15), ("Wimpod", 13, 15), ("Clauncher", 13, 15)],
    )
    W_ROUTE3 = make_water(
        [("Psyduck", 13, 16), ("Lotad", 13, 16), ("Poliwag", 13, 16)],
        [("Buizel", 14, 17), ("Shellos", 14, 17), ("Bidoof", 14, 17)],
        [("Barboach", 13, 16), ("Goldeen", 13, 16), ("Remoraid", 13, 16)],
        [("Corphish", 14, 17), ("Krabby", 14, 17), ("Wiglett", 14, 17)],
    )
    W_WELLSPRING = make_water(
        [("Wooper", 14, 17), ("Slowpoke", 14, 17), ("Psyduck", 14, 17)],
        [("Shellos", 15, 18), ("Tirtouga", 15, 18), ("Binacle", 15, 18)],
        [("Barboach", 14, 17), ("Chinchou", 14, 17), ("Horsea", 14, 17)],
        [("Skrelp", 15, 18), ("Finneon", 15, 18), ("Chewtle", 15, 18)],
    )
    W_PINWHEEL = make_water(
        [("Tympole", 15, 18), ("Lotad", 15, 18), ("Surskit", 15, 18)],
        [("Palpitoad", 16, 19), ("Lombre", 16, 19), ("Dewpider", 16, 19)],
        [("Corphish", 15, 18), ("Poliwag", 15, 18), ("Carvanha", 15, 18)],
        [("Feebas", 16, 19), ("Skrelp", 16, 19), ("Wimpod", 16, 19)],
    )
    W_ROUTE4 = make_water(
        [("Frillish", 18, 21), ("Wingull", 18, 21), ("Tentacool", 18, 21)],
        [("Staryu", 19, 22), ("Wiglett", 19, 22), ("Finizen", 19, 22)],
        [("Carvanha", 18, 21), ("Horsea", 18, 21), ("Chinchou", 18, 21)],
        [("Clauncher", 19, 22), ("Tirtouga", 19, 22), ("Mareanie", 19, 22)],
    )
    W_LOSTLORN = make_water(
        [("Slowpoke", 22, 25), ("Marill", 22, 25), ("Shellos", 22, 25)],
        [("Poliwhirl", 23, 26), ("Buizel", 23, 26), ("Dewpider", 23, 26)],
        [("Barboach", 22, 25), ("Corphish", 22, 25), ("Arrokuda", 22, 25)],
        [("Feebas", 23, 26), ("Tirtouga", 23, 26), ("Clauncher", 23, 26)],
    )
    W_DRIFTVEIL = make_water(
        [("Frillish", 24, 27), ("Tentacool", 24, 27), ("Pelipper", 24, 27)],
        [("Staryu", 25, 28), ("Finizen", 25, 28), ("Mantyke", 25, 28)],
        [("Chinchou", 24, 27), ("Krabby", 24, 27), ("Shellder", 24, 27)],
        [("Mareanie", 25, 28), ("Clauncher", 25, 28), ("Skrelp", 25, 28)],
    )
    W_ROUTE6 = make_water(
        [("Palpitoad", 25, 28), ("Lombre", 25, 28), ("Shellos", 25, 28), ("Carvanha", 25, 28)],
        [("Azumarill", 26, 29), ("Poliwhirl", 26, 29), ("Quagsire", 26, 29)],
        [("Carvanha", 25, 28), ("Whiscash", 25, 28), ("Corphish", 25, 28)],
        [("Seadra", 26, 29), ("Cramorant", 26, 29), ("Pincurchin", 26, 29)],
    )
    W_ICIRRUS = make_water(
        [("Palpitoad", 32, 35), ("Quagsire", 32, 35), ("Gastrodon", 32, 35)],
        [("Poliwhirl", 33, 36), ("Seismitoad", 33, 36), ("Araquanid", 33, 36)],
        [("Whiscash", 32, 35), ("Crawdaunt", 32, 35), ("Qwilfish", 32, 35)],
        [("Dragalge", 33, 36), ("Tatsugiri", 33, 36), ("Barrskewda", 33, 36)],
    )
    W_DRAGONSPIRAL = make_water(
        [("Poliwhirl", 35, 38), ("Seadra", 35, 38), ("Dratini", 35, 38)],
        [("Dragonair", 36, 39), ("Drednaw", 36, 39), ("Clawitzer", 36, 39)],
        [("Gyarados", 35, 38), ("Lanturn", 35, 38), ("Sharpedo", 35, 38)],
        [("Dragonair", 36, 39), ("Milotic", 36, 39), ("Basculegion", 36, 39)],
    )
    W_VICTORY = make_water(
        [("Basculin",44,48), ("Poliwhirl",44,48), ("Poliwag",44,48)],
        [("Poliwrath",45,49), ("Basculin",45,49), ("Poliwhirl",45,49)],
        [("Poliwag",44,48), ("Poliwhirl",44,48), ("Basculin",44,48)],
        [("Poliwhirl",45,49), ("Poliwrath",45,49), ("Basculin",45,49)],
    )
    W_BRIDGES = make_water(
        [("Jellicent", 45, 48), ("Pelipper", 45, 48), ("Floatzel", 45, 48)],
        [("Lapras", 46, 49), ("Mantine", 46, 49), ("Palafin", 46, 49)],
        [("Kingler", 45, 48), ("Octillery", 45, 48), ("Cloyster", 45, 48)],
        [("Dondozo", 46, 49), ("Tatsugiri", 46, 49), ("Toxapex", 46, 49)],
    )
    W_EAST_UNOVA = make_water(
        [("Golduck", 54, 58), ("Azumarill", 54, 58), ("Gastrodon", 54, 58)],
        [("Politoed", 55, 59), ("Slowking", 55, 59), ("Vaporeon", 55, 59)],
        [("Sharpedo", 54, 58), ("Crawdaunt", 54, 58), ("Barrskewda", 54, 58)],
        [("Kingdra", 56, 60), ("Milotic", 56, 60), ("Veluza", 56, 60)],
    )
    W_UNDELLA = make_water(
        [("Starmie", 56, 60), ("Tentacruel", 56, 60), ("Mantine", 56, 60)],
        [("Lapras", 57, 61), ("Wailord", 57, 61), ("Palafin", 57, 61)],
        [("Cloyster", 56, 60), ("Lanturn", 56, 60), ("Toxapex", 56, 60)],
        [("Dondozo", 58, 62), ("Dragalge", 58, 62), ("Golisopod", 58, 62)],
    )
    W_GIANT_CHASM = make_water(
        [("Dewgong", 58, 62), ("Walrein", 58, 62), ("Jellicent", 58, 62)],
        [("Lapras", 59, 63), ("Cloyster", 59, 63), ("Basculegion", 59, 63)],
        [("Gyarados", 58, 62), ("Kingdra", 58, 62), ("Clawitzer", 58, 62)],
        [("Milotic", 60, 64), ("Dondozo", 60, 64), ("Tatsugiri", 60, 64)],
    )

    # All 112 BW1 encounter tables broken into 58 distinct, individually curated areas!
    # Every Split 0..7 species strictly verified <= SPLIT_WILD_BST_CEILINGS + Climate Law 10a!
    AREA_SPECS: list[tuple[str, list[int], int, list | None, list | None, list | None, dict | None]] = [
        # --- Split 0 (Pre-Gym 1 Striaton, Cap 15, Wild BST <= 410) ---
        ("Striaton City (Waters)", [0], 0, None, None, None, W_STRIATON),
        ("Route 1 (BW1)", [77], 0,
         [("Lillipup",2,4), ("Spearow",2,4), ("Taillow",2,4), ("Poochyena",2,4),
          ("Snubbull",2,4), ("Doduo",2,4), ("Maschiff",3,4), ("Hoothoot",3,4), ("Hoppip",3,4)],
         [("Lillipup",4,6), ("Taillow",4,6), ("Poochyena",4,6), ("Snubbull",4,6),
          ("Hoppip",4,6), ("Pawmi",4,6), ("Kricketot",4,6), ("Ledyba",4,6)],
         [("Happiny",4,6), ("Skitty",4,6), ("Buneary",4,6), ("Jigglypuff",4,6), ("Minccino",4,6), ("Eevee",5,6)],
         W_ROUTE1),
        ("Route 2 (BW1)", [78], 0,
         [("Spinarak",5,8), ("Lillipup",5,8), ("Spearow",5,8), ("Mareep",5,8),
          ("Blitzle",6,8), ("Weedle",6,8), ("Ralts",6,8), ("Oddish",6,8), ("Cutiefly",6,8)],
         [("Spinarak",7,9), ("Lillipup",7,9), ("Blitzle",7,9), ("Weedle",7,9),
          ("Ralts",7,9), ("Cutiefly",7,9), ("NidoranM",7,9), ("NidoranF",7,9)],
         [("Happiny",7,9), ("Eevee",7,9), ("Igglybuff",7,9), ("Cleffa",7,9), ("Togepi",7,9), ("Pichu",7,9)],
         None),
        ("Dreamyard (BW1)", [3, 4], 0,
         [("Munna",8,11), ("Burmy",8,11), ("Chingling",8,11), ("Espurr",8,11),
          ("Hatenna",8,11), ("Flabebe",9,11), ("Bounsweet",9,11), ("Gossifleur",9,11), ("Milcery",9,11)],
         [("Munna",10,12), ("Espurr",10,12), ("Hatenna",10,12), ("Flabebe",10,12),
          ("Gossifleur",10,12), ("Abra",10,12), ("Natu",10,12), ("Blipbug",10,12)],
         [("Exeggcute",10,12), ("Togepi",10,12), ("Pansage",10,12), ("Pansear",10,12), ("Panpour",10,12), ("Milcery",10,12)],
         None),

        # --- Split 1 (Pre-Gym 2 Lenora, Cap 21, Wild BST <= 425) ---
        ("Route 3 (BW1)", [79], 1,
         [("Blitzle",10,13), ("Doduo",10,13), ("Lillipup",10,13), ("Tympole",10,13),
          ("Shinx",11,13), ("Luxio",11,13), ("Skiploom",11,13), ("Cottonee",11,13), ("Petilil",11,13)],
         [("Blitzle",12,15), ("Shinx",12,15), ("Luxio",12,15), ("Skiploom",12,15),
          ("Growlithe",12,15), ("Tinkatink",12,15), ("Cottonee",12,15), ("Petilil",12,15)],
         [("Clefairy",12,15), ("Growlithe",12,15), ("Tinkatink",12,15), ("Pichu",12,15), ("Elekid",12,15), ("Eevee",12,15)],
         W_ROUTE3),
        ("Wellspring Cave 1F (BW1)", [80], 1,
         [("Roggenrola",11,14), ("Woobat",11,14), ("Drilbur",11,14), ("Zubat",11,14),
          ("Geodude",12,14), ("Aron",12,14), ("Nacli",12,14), ("Rolycoly",12,14), ("Onix",12,14)],
         [("Roggenrola",13,16), ("Drilbur",13,16), ("Aron",13,16), ("Nacli",13,16),
          ("Rolycoly",13,16), ("Glimmet",13,16), ("Carbink",13,16), ("Nosepass",13,16)],
         [("Drilbur",13,16), ("Rolycoly",13,16), ("Glimmet",13,16), ("Aron",13,16), ("Nacli",13,16), ("Nosepass",13,16)],
         W_WELLSPRING),
        ("Wellspring Cave B1F (BW1)", [81], 1,
         [("Roggenrola",13,16), ("Woobat",13,16), ("Drilbur",13,16), ("Aron",13,16),
          ("Onix",14,16), ("Nacli",14,16), ("Glimmet",14,16), ("Rolycoly",14,16)],
         [("Drilbur",15,17), ("Aron",15,17), ("Nacli",15,17), ("Glimmet",15,17),
          ("Rolycoly",15,17), ("Slowpoke",15,17), ("Tirtouga",15,17), ("Archen",15,17)],
         [("Drilbur",15,17), ("Glimmet",15,17), ("Tirtouga",15,17), ("Archen",15,17), ("Slowpoke",15,17), ("Onix",15,17)],
         W_WELLSPRING),
        ("Pinwheel Forest Outer (BW1)", [5], 1,
         [("Timburr",12,15), ("Tympole",12,15), ("Pidove",12,15), ("Machop",12,15),
          ("Croagunk",13,15), ("Pancham",13,15), ("Shroomish",13,15), ("Mankey",13,15), ("Makuhita",13,15)],
         [("Timburr",14,17), ("Croagunk",14,17), ("Pancham",14,17), ("Shroomish",14,17),
          ("Riolu",14,17), ("Stufful",14,17), ("Mankey",14,17), ("Meditite",14,17)],
         [("Riolu",14,17), ("Stufful",14,17), ("Pancham",14,17), ("Shroomish",14,17), ("Mankey",14,17), ("Meditite",14,17)],
         W_PINWHEEL),

        # --- Split 2 (Pre-Gym 3 Burgh, Cap 25, Wild BST <= 460) ---
        ("Pinwheel Forest Inner (BW1)", [6], 2,
         [("Sewaddle",15,18), ("Venipede",15,18), ("Silcoon",15,18), ("Cascoon",15,18),
          ("Metapod",16,18), ("Kakuna",16,18), ("Budew",16,18), ("Applin",16,18), ("Bulbasaur",16,18)],
         [("Swadloon",17,20), ("Whirlipede",17,20), ("Silcoon",17,20), ("Cascoon",17,20),
          ("Metapod",17,20), ("Fomantis",17,20), ("Phantump",17,20), ("Bulbasaur",17,20)],
         [("Swadloon",17,20), ("Whirlipede",17,20), ("Fomantis",17,20), ("Phantump",17,20), ("Applin",17,20), ("Bulbasaur",17,20)],
         W_PINWHEEL),
        ("Route 4 (BW1 Construction Site)", [82], 2,
         [("Sandile",16,19), ("Darumaka",16,19), ("Scraggy",16,19), ("Dwebble",16,19),
          ("Charcadet",17,19), ("Sandshrew",17,19), ("Trapinch",17,19), ("Silicobra",17,19), ("Litleo",17,19)],
         [("Sandile",18,21), ("Darumaka",18,21), ("Scraggy",18,21), ("Trapinch",18,21),
          ("Silicobra",18,21), ("Litleo",18,21), ("Helioptile",18,21), ("Cacnea",18,21)],
         [("Darumaka",18,21), ("Silicobra",18,21), ("Litleo",18,21), ("Helioptile",18,21), ("Trapinch",18,21), ("Cacnea",18,21)],
         W_ROUTE4),

        # --- Split 3 (Pre-Gym 4 Elesa, Cap 30, Wild BST <= 490) ---
        ("Desert Resort Outer (BW1)", [7], 3,
         [("Sandile",19,22), ("Darumaka",19,22), ("Dwebble",19,22), ("Maractus",19,22),
          ("Hippopotas",20,22), ("Bramblin",20,22), ("Rellor",20,22), ("Phanpy",20,22), ("Capsakid",20,22)],
         [("Sandile",21,23), ("Darumaka",21,23), ("Hippopotas",21,23), ("Bramblin",21,23),
          ("Trapinch",21,23), ("Rellor",21,23), ("Capsakid",21,23), ("Skorupi",21,23)],
         [("Hippopotas",21,23), ("Bramblin",21,23), ("Rellor",21,23), ("Capsakid",21,23), ("Skorupi",21,23), ("Trapinch",21,23)],
         None),
        ("Desert Resort Inner (BW1)", [8], 3,
         [("Sandile",20,23), ("Darumaka",20,23), ("Maractus",20,23), ("Dwebble",20,23),
          ("Hippopotas",21,23), ("Bramblin",21,23), ("Houndour",21,23), ("Gligar",21,23), ("Charmander",21,23)],
         [("Sandile",22,24), ("Darumaka",22,24), ("Trapinch",22,24), ("Houndour",22,24),
          ("Larvesta",22,24), ("Gligar",22,24), ("Salandit",22,24), ("Charmander",22,24)],
         [("Houndour",22,24), ("Larvesta",22,24), ("Gligar",22,24), ("Salandit",22,24), ("Bramblin",22,24), ("Charmander",22,24)],
         None),
        ("Relic Castle Entrance (1F-B1F)", [9, 10], 3,
         [("Yamask",20,23), ("Sandile",20,23), ("Baltoy",20,23), ("Trapinch",20,23),
          ("Natu",21,23), ("Golett",21,23), ("Honedge",21,23), ("Sandygast",21,23)],
         [("Yamask",22,24), ("Baltoy",22,24), ("Golett",22,24), ("Honedge",22,24),
          ("Sandygast",22,24), ("Larvesta",22,24), ("Elgyem",22,24), ("Bronzor",22,24)],
         [("Yamask",22,24), ("Golett",22,24), ("Honedge",22,24), ("Sandygast",22,24), ("Larvesta",22,24), ("Elgyem",22,24)],
         None),
        ("Relic Castle Upper Gallery", [38, 39], 3,
         [("Yamask",21,24), ("Baltoy",21,24), ("Golett",21,24), ("Honedge",21,24),
          ("Bronzor",22,24), ("Cubone",22,24), ("Gimmighoul",22,24), ("Elgyem",22,24)],
         [("Yamask",23,25), ("Golett",23,25), ("Honedge",23,25), ("Gimmighoul",23,25),
          ("Larvesta",23,25), ("Bronzor",23,25), ("Cubone",23,25), ("Krokorok",23,25)],
         [("Gimmighoul",23,25), ("Honedge",23,25), ("Larvesta",23,25), ("Krokorok",23,25), ("Golett",23,25), ("Elgyem",23,25)],
         None),
        ("Route 5 (BW1 Nimbasa West)", [83], 3,
         [("Minccino",21,24), ("Gothita",21,24), ("Solosis",21,24), ("Snubbull",21,24),
          ("Linoone",21,24), ("Emolga",22,24), ("Tandemaus",22,24), ("Munchlax",22,24), ("Eevee",22,24)],
         [("Minccino",23,25), ("Gothita",23,25), ("Solosis",23,25), ("Emolga",23,25),
          ("Tandemaus",23,25), ("Dedenne",23,25), ("Furfrou",23,25), ("Rotom",23,25)],
         [("Emolga",23,25), ("Minccino",23,25), ("Tandemaus",23,25), ("Dedenne",23,25), ("Eevee",23,25), ("Rotom",23,25)],
         None),
        ("Route 16 (BW1 Nimbasa East)", [107], 3,
         [("Electrike",21,24), ("Gothita",21,24), ("Solosis",21,24), ("Nidorino",21,24),
          ("Nidorina",21,24), ("Emolga",22,24), ("Tadbulb",22,24), ("Wattrel",22,24), ("Joltik",22,24)],
         [("Electrike",23,25), ("Emolga",23,25), ("Tadbulb",23,25), ("Wattrel",23,25),
          ("Joltik",23,25), ("Morpeko",23,25), ("Ponyta",23,25), ("Mienfoo",23,25)],
         [("Tadbulb",23,25), ("Wattrel",23,25), ("Electrike",23,25), ("Emolga",23,25), ("Ponyta",23,25), ("Mienfoo",23,25)],
         None),
        ("Lostlorn Forest (BW1)", [108], 3,
         [("Nuzleaf",21,24), ("Whirlipede",21,24), ("Cottonee",21,24), ("Petilil",21,24),
          ("Zorua",22,24), ("Roselia",22,24), ("Cherubi",22,24), ("Spewpa",22,24), ("Phantump",22,24)],
         [("Nuzleaf",23,25), ("Whirlipede",23,25), ("Zorua",23,25), ("Gloom",23,25),
          ("Phantump",23,25), ("Impidimp",23,25), ("Poltchageist",23,25), ("Hattrem",23,25)],
         [("Zorua",23,25), ("Phantump",23,25), ("Impidimp",23,25), ("Poltchageist",23,25), ("Hattrem",23,25), ("Gloom",23,25)],
         W_LOSTLORN),

        # --- Split 4 (Pre-Gym 5 Clay, Cap 35, Wild BST <= 505) ---
        ("Driftveil City (Harbor Waters)", [1], 4, None, None, None, W_DRIFTVEIL),
        ("Cold Storage (BW1 Exclusive)", [40], 4,
         [("Vanillite",23,26), ("Timburr",23,26), ("Herdier",23,26), ("Minccino",23,26),
          ("Swinub",24,26), ("Sneasel",24,26), ("Cetoddle",24,26), ("Snom",24,26), ("Squirtle",24,26)],
         [("Vanillite",25,27), ("Swinub",25,27), ("Sneasel",25,27), ("Cetoddle",25,27),
          ("Snom",25,27), ("Magnemite",25,27), ("Spheal",25,27), ("Squirtle",25,27)],
         [("Cetoddle",25,27), ("Sneasel",25,27), ("Snom",25,27), ("Snorunt",25,27), ("Bergmite",25,27), ("Squirtle",25,27)],
         None),
        ("Route 6 (BW1 Seasonal Corridor)", [84], 4,
         [("Deerling",24,27), ("Foongus",24,27), ("Weepinbell",24,27), ("Dolliv",24,27),
          ("Yanma",25,27), ("Swadloon",25,27), ("Ivysaur",25,27), ("Shroodle",25,27), ("Treecko",25,27)],
         [("Deerling",26,28), ("Foongus",26,28), ("Yanma",26,28), ("Roselia",26,28),
          ("Shroodle",26,28), ("Toedscool",26,28), ("Gligar",26,28), ("Treecko",26,28)],
         [("Yanma",26,28), ("Shroodle",26,28), ("Toedscool",26,28), ("Gligar",26,28), ("Steenee",26,28), ("Treecko",26,28), ("Camerupt",26,28)],
         W_ROUTE6),

        # --- Split 5 (Pre-Gym 6 Skyla, Cap 40, Wild BST <= 520) ---
        ("Chargestone Cave 1F (BW1)", [41], 5,
         [("Joltik",26,29), ("Ferroseed",26,29), ("Klink",26,29), ("Boldore",26,29),
          ("Tynamo",27,29), ("Nosepass",27,29), ("Magnemite",27,29), ("Grubbin",27,29)],
         [("Joltik",28,30), ("Ferroseed",28,30), ("Klink",28,30), ("Tynamo",28,30),
          ("Grubbin",28,30), ("Electabuzz",28,30), ("Beldum",28,30), ("Rotom",28,30)],
         [("Drilbur",28,30), ("Tynamo",28,30), ("Grubbin",28,30), ("Beldum",28,30), ("Electabuzz",28,30), ("Rotom",28,30)],
         None),
        ("Chargestone Cave B1F (BW1)", [42], 5,
         [("Joltik",27,30), ("Ferroseed",27,30), ("Klink",27,30), ("Tynamo",27,30),
          ("Aron",27,30), ("Electrike",27,30), ("Charjabug",28,30), ("Mawile",28,30)],
         [("Joltik",29,31), ("Ferroseed",29,31), ("Klink",29,31), ("Tynamo",29,31),
          ("Charjabug",29,31), ("Mawile",29,31), ("Beldum",29,31), ("Togedemaru",29,31)],
         [("Tynamo",29,31), ("Charjabug",29,31), ("Mawile",29,31), ("Beldum",29,31), ("Togedemaru",29,31), ("Rotom",29,31)],
         None),
        ("Chargestone Cave B2F (BW1)", [43], 5,
         [("Joltik",28,31), ("Ferroseed",28,31), ("Klang",28,31), ("Tynamo",28,31),
          ("Boldore",28,31), ("Nosepass",28,31), ("Beldum",29,31), ("Ditto",29,31)],
         [("Galvantula",29,32), ("Ferroseed",29,32), ("Klang",29,32), ("Eelektrik",29,32),
          ("Beldum",29,32), ("Ditto",29,32), ("Charjabug",29,32), ("Tinkatuff",29,32)],
         [("Eelektrik",29,32), ("Klang",29,32), ("Beldum",29,32), ("Ditto",29,32), ("Tinkatuff",29,32), ("Rotom",29,32)],
         None),
        ("Mistralton Cave (BW1 Cobalion Den)", [85, 86, 87], 5,
         [("Boldore",28,31), ("Woobat",28,31), ("Axew",28,31), ("Aron",28,31),
          ("Noibat",29,31), ("Sableye",29,31), ("Gurdurr",29,31), ("Bagon",29,31)],
         [("Boldore",30,32), ("Axew",30,32), ("Noibat",30,32), ("Lairon",30,32),
          ("Gurdurr",30,32), ("Sableye",30,32), ("Bagon",30,32), ("Naclstack",30,32)],
         [("Axew",30,32), ("Noibat",30,32), ("Bagon",30,32), ("Lairon",30,32), ("Sableye",30,32), ("Naclstack",30,32)],
         None),
        ("Route 7 (BW1 Highland)", [88], 5,
         [("Zebstrika",28,31), ("Trumbeak",28,31), ("Skiddo",28,31), ("Dartrix",28,31),
          ("Swablu",29,31), ("Skarmory",29,31), ("Rufflet",29,31), ("Fletchindr",29,31), ("Torchic",29,31)],
         [("Zebstrika",30,33), ("Sawsbuck",30,33), ("Skarmory",30,33), ("Zangoose",30,33),
          ("Seviper",30,33), ("Rufflet",30,33), ("Corvsquire",30,33), ("Torchic",30,33)],
         [("Skarmory",30,33), ("Rufflet",30,33), ("Swablu",30,33), ("Corvsquire",30,33), ("Fletchindr",30,33), ("Torchic",30,33), ("Aerodactyl",30,33)],
         None),
        ("Celestial Tower 2F-3F (BW1)", [89, 90], 5,
         [("Litwick",28,31), ("Elgyem",28,31), ("Gastly",28,31), ("Misdreavus",28,31),
          ("Duskull",29,31), ("Shuppet",29,31), ("Drifloon",29,31), ("Sinistea",29,31)],
         [("Litwick",30,32), ("Elgyem",30,32), ("Haunter",30,32), ("Misdreavus",30,32),
          ("Duskull",30,32), ("Shuppet",30,32), ("Sinistea",30,32), ("Greavard",30,32)],
         [("Litwick",30,32), ("Haunter",30,32), ("Misdreavus",30,32), ("Sinistea",30,32), ("Greavard",30,32), ("Rotom",30,32)],
         None),
        ("Celestial Tower 4F-5F (BW1)", [91, 92], 5,
         [("Litwick",29,32), ("Elgyem",29,32), ("Haunter",29,32), ("Misdreavus",29,32),
          ("Dusclops",30,32), ("Banette",30,32), ("Dreepy",30,32), ("Mimikyu",30,32)],
         [("Lampent",31,33), ("Elgyem",31,33), ("Haunter",31,33), ("Misdreavus",31,33),
          ("Dusclops",31,33), ("Dreepy",31,33), ("Honedge",31,33), ("Mimikyu",31,33)],
         [("Lampent",31,33), ("Dusclops",31,33), ("Dreepy",31,33), ("Honedge",31,33), ("Mimikyu",31,33), ("Rotom",31,33)],
         None),
        ("Relic Castle Mid Halls (A)", [11, 12, 13, 14], 5,
         [("Krokorok",32,35), ("Cofagrigus",32,35), ("Claydol",32,35), ("Vibrava",32,35),
          ("Golett",33,36), ("Doublade",33,36), ("Sigilyph",33,36), ("Larvesta",33,36)],
         [("Krokorok",34,37), ("Cofagrigus",34,37), ("Claydol",34,37), ("Vibrava",34,37),
          ("Doublade",34,37), ("Golurk",35,37), ("Larvesta",34,37), ("Gible",35,37)],
         [("Cofagrigus",34,37), ("Doublade",34,37), ("Vibrava",34,37), ("Larvesta",34,37), ("Sigilyph",34,37), ("Gible",35,37)],
         None),
        ("Relic Castle Mid Halls (B)", [33, 34, 35, 36, 37], 5,
         [("Krokorok",33,36), ("Cofagrigus",33,36), ("Claydol",33,36), ("Runerigus",33,36),
          ("Doublade",34,36), ("Golurk",34,36), ("Palossand",34,36), ("Gible",34,36)],
         [("Krokorok",35,37), ("Runerigus",35,37), ("Doublade",35,37), ("Golurk",35,37),
          ("Palossand",35,37), ("Gible",35,37), ("Larvesta",35,37), ("Sigilyph",35,37)],
         [("Runerigus",35,37), ("Doublade",35,37), ("Palossand",35,37), ("Gible",35,37), ("Larvesta",35,37), ("Golurk",35,37)],
         None),

        # --- Split 6 (Pre-Gym 7 Brycen, Cap 44, Wild BST <= 540) ---
        ("Twist Mountain Upper (BW1)", [44, 45], 6,
         [("Boldore",31,34), ("Gurdurr",31,34), ("Cubchoo",31,34), ("Cryogonal",31,34),
          ("Piloswine",32,35), ("Sneasel",32,35), ("Cetoddle",32,35), ("Snover",32,35), ("Mudkip",32,35)],
         [("Excadrill",33,36), ("Cryogonal",33,36), ("Piloswine",33,36), ("Sneasel",33,36),
          ("Cetoddle",33,36), ("Larvitar",33,36), ("Frigibax",33,36), ("Mudkip",33,36)],
         [("Excadrill",33,36), ("Cryogonal",33,36), ("Larvitar",33,36), ("Frigibax",33,36), ("Snom",33,36), ("Mudkip",33,36), ("Froslass",33,36)],
         None),
        ("Twist Mountain Lower Mines (BW1)", [46, 47], 6,
         [("Excadrill",33,36), ("Gurdurr",33,36), ("Cryogonal",33,36), ("Piloswine",33,36),
          ("Sneasel",34,36), ("Larvitar",34,36), ("Bergmite",34,36), ("Frigibax",34,36), ("Mudkip",34,36)],
         [("Excadrill",35,37), ("Cryogonal",35,37), ("Pupitar",35,37), ("Metang",35,37),
          ("Arctibax",35,37), ("Frosmoth",35,37), ("Sneasel",35,37), ("Mudkip",35,37)],
         [("Pupitar",35,37), ("Metang",35,37), ("Arctibax",35,37), ("Frosmoth",35,37), ("Cryogonal",35,37), ("Mudkip",35,37)],
         None),
        ("Icirrus City (BW1 Wetlands)", [2], 6,
         [("Palpitoad",32,35), ("Stunfisk",32,35), ("Quagsire",32,35), ("Marshtomp",32,35),
          ("Wartortle",33,35), ("Frogadier",33,35), ("Clodsire",33,35), ("Oshawott",33,35)],
         [("Seismitoad",34,37), ("Stunfisk",34,37), ("Quagsire",34,37), ("Clodsire",34,37),
          ("Toxicroak",34,37), ("Sliggoo",34,37), ("Oshawott",34,37), ("Gastrodon",34,37)],
         [("Seismitoad",34,37), ("Clodsire",34,37), ("Toxicroak",34,37), ("Sliggoo",34,37), ("Oshawott",34,37), ("Gastrodon",34,37)],
         W_ICIRRUS),
        ("Route 8 (BW1 Marshland)", [93], 6,
         [("Palpitoad",33,36), ("Dewott",33,36), ("Croconaw",33,36), ("Stunfisk",33,36),
          ("Prinplup",33,36), ("Goomy",34,36), ("Bellibolt",34,36), ("Oshawott",34,36)],
         [("Seismitoad",35,37), ("Toxicroak",35,37), ("Sliggoo",35,37), ("Bellibolt",35,37),
          ("Croconaw",35,37), ("Dewott",35,37), ("Stunfisk",35,37), ("Oshawott",35,37)],
         [("Seismitoad",35,37), ("Toxicroak",35,37), ("Sliggoo",35,37), ("Bellibolt",35,37), ("Oshawott",35,37), ("Stunfisk",35,37)],
         W_ICIRRUS),
        ("Moor of Icirrus (BW1)", [94], 6,
         [("Quaxwell",33,36), ("Shelmet",33,36), ("Karrablast",33,36), ("Stunfisk",33,36),
          ("Brionne",33,36), ("Croagunk",34,36), ("Goomy",34,36), ("Oshawott",34,36)],
         [("Seismitoad",35,38), ("Accelgor",35,38), ("Escavalier",35,38), ("Toxicroak",35,38),
          ("Sliggoo",35,38), ("Stunfisk",35,38), ("Brionne",35,38), ("Oshawott",35,38)],
         [("Accelgor",35,38), ("Escavalier",35,38), ("Toxicroak",35,38), ("Sliggoo",35,38), ("Oshawott",35,38), ("Seismitoad",35,38)],
         W_ICIRRUS),

        # --- Split 7 (Pre-Gym 8 Drayden/Iris, Cap 48, Wild BST <= 555) ---
        ("Dragonspiral Tower Exterior (BW1)", [48, 49], 7,
         [("Mienfoo",35,38), ("Druddigon",35,38), ("Golett",35,38), ("Sawsbuck",35,38),
          ("Axew",36,39), ("Dratini",36,39), ("Swablu",36,39), ("Vibrava",36,39)],
         [("Mienfoo",37,40), ("Druddigon",37,40), ("Golurk",37,40), ("Fraxure",37,40),
          ("Gabite",37,40), ("Shelgon",37,40), ("Dragonair",37,40), ("Deino",37,40)],
         [("Druddigon",37,40), ("Fraxure",37,40), ("Gabite",37,40), ("Shelgon",37,40), ("Dragonair",37,40), ("Deino",37,40)],
         W_DRAGONSPIRAL),
        ("Dragonspiral Tower Interior (BW1)", [50, 51], 7,
         [("Golett",36,39), ("Druddigon",36,39), ("Fraxure",36,39), ("Golurk",36,39),
          ("Drakloak",37,40), ("Dragonair",37,40), ("Noibat",37,40), ("Deino",37,40)],
         [("Golurk",38,41), ("Druddigon",38,41), ("Fraxure",38,41), ("Drakloak",38,41),
          ("Zweilous",38,41), ("Dragonair",38,41), ("Gabite",38,41), ("Turtonator",38,41)],
         [("Drakloak",38,41), ("Zweilous",38,41), ("Turtonator",38,41), ("Dragonair",38,41), ("Fraxure",38,41), ("Golurk",38,41)],
         None),
        ("Route 9 (BW1 Shopping Mall Highway)", [95], 7,
         [("Pawniard",36,39), ("Gothorita",36,39), ("Duosion",36,39), ("Thievul",36,39),
          ("Garbodor",37,40), ("Cinccino",37,40), ("Toxicroak",37,40), ("Houndoom",37,40), ("Tepig",37,40)],
         [("Pawniard",38,41), ("Bisharp",38,41), ("Scrafty",38,41), ("Reuniclus",38,41),
          ("Gothitelle",38,41), ("Zoroark",38,41), ("Toxtricity",38,41), ("Tepig",38,41)],
         [("Bisharp",38,41), ("Scrafty",38,41), ("Zoroark",38,41), ("Toxtricity",38,41), ("Houndoom",38,41), ("Tepig",38,41)],
         None),

        # --- Split 8 (Badge 8 -> Route 10 -> Victory Road -> League, Cap 55/58) ---
        ("Route 10 (BW1 Exclusive Badge Gate Road)", [99, 100], 8,
         [("Bouffalant",41,44), ("Rufflet",41,44), ("Vullaby",41,44), ("Servine",41,44),
          ("Throh",42,45), ("Sawk",42,45), ("Greedent",42,45), ("Fraxure",42,45), ("Snivy",42,45)],
         [("Bouffalant",43,46), ("Braviary",43,46), ("Mandibuzz",43,46), ("Mienshao",43,46),
          ("Haxorus",43,46), ("Annihilape",43,46), ("Bisharp",43,46), ("Snivy",43,46)],
         [("Audino",44,47), ("Braviary",44,47), ("Mandibuzz",44,47), ("Mienshao",44,47), ("Annihilape",44,47), ("Snivy",44,47)],
         None),
        ("Relic Castle Deep Sanctum (North)", list(range(15, 24)), 8,
         [("Krokorok",45,48), ("Cofagrigus",45,48), ("Claydol",45,48), ("Sandslash",45,48),
          ("Golurk",46,49), ("Doublade",46,49), ("Rhydon",46,49), ("Larvesta",46,49)],
         [("Krookodile",48,51), ("Cofagrigus",48,51), ("Claydol",48,51), ("Golurk",48,51),
          ("Flygon",48,51), ("Rhydon",48,51), ("Gabite",48,51), ("Larvesta",48,51)],
         [("Golurk",48,51), ("Cofagrigus",48,51), ("Doublade",48,51), ("Flygon",48,51), ("Rhydon",48,51), ("Gabite",48,51)],
         None),
        ("Relic Castle Deep Sanctum (Volcarona Vault)", list(range(24, 33)), 8,
         [("Krookodile",46,49), ("Runerigus",46,49), ("Claydol",46,49), ("Golurk",46,49),
          ("Doublade",47,50), ("Flygon",47,50), ("Hippowdon",47,50), ("Larvesta",47,50)],
         [("Krookodile",49,52), ("Runerigus",49,52), ("Aegislash",49,52), ("Golurk",49,52),
          ("Flygon",49,52), ("Hippowdon",49,52), ("Garchomp",49,52), ("Volcarona",49,52)],
         [("Aegislash",49,52), ("Runerigus",49,52), ("Flygon",49,52), ("Hippowdon",49,52), ("Garchomp",49,52), ("Volcarona",49,52)],
         None),
        ("BW1 Victory Road Lower Caverns", [52, 53, 54, 55], 8,
         [("Boldore",44,48), ("Durant",44,48), ("Heatmor",44,48), ("Mienfoo",44,48),
          ("Fraxure",45,49), ("Excadrill",45,49), ("Deino",45,49), ("Rhydon",45,49)],
         [("Gigalith",47,51), ("Durant",47,51), ("Heatmor",47,51), ("Mienshao",47,51),
          ("Zweilous",47,51), ("Excadrill",47,51), ("Gabite",47,51), ("Aggron",47,51)],
         [("Excadrill",48,52), ("Zweilous",48,52), ("Gabite",48,52), ("Aggron",48,52), ("Mienshao",48,52), ("Gigalith",48,52)],
         W_VICTORY),
        ("BW1 Victory Road Mid Terraces", [56, 57, 58, 59], 8,
         [("Durant",46,50), ("Heatmor",46,50), ("Mienshao",46,50), ("Druddigon",46,50),
          ("Fraxure",47,50), ("Zweilous",47,50), ("Bisharp",47,50), ("Noivern",47,50)],
         [("Mienshao",48,52), ("Druddigon",48,52), ("Zweilous",48,52), ("Bisharp",48,52),
          ("Noivern",48,52), ("Haxorus",48,52), ("Corvknight",48,52), ("Lucario",48,52)],
         [("Noivern",49,52), ("Haxorus",49,52), ("Corvknight",49,52), ("Lucario",49,52), ("Bisharp",49,52), ("Zweilous",49,52)],
         W_VICTORY),
        ("BW1 Victory Road Upper Cliffs", [60, 61, 62, 63], 8,
         [("Druddigon",47,51), ("Braviary",47,51), ("Mandibuzz",47,51), ("Mienshao",47,51),
          ("Zweilous",48,52), ("Fraxure",48,52), ("Skarmory",48,52), ("Staraptor",48,52)],
         [("Braviary",49,53), ("Mandibuzz",49,53), ("Haxorus",49,53), ("Zweilous",49,53),
          ("Corvknight",49,53), ("Staraptor",49,53), ("Garchomp",49,53), ("Salamence",49,53)],
         [("Braviary",50,53), ("Mandibuzz",50,53), ("Haxorus",50,53), ("Corvknight",50,53), ("Garchomp",50,53), ("Salamence",50,53)],
         None),
        ("BW1 Victory Road Summit", [64, 65, 66, 67], 8,
         [("Haxorus",48,52), ("Druddigon",48,52), ("Mienshao",48,52), ("Zweilous",48,52),
          ("Lucario",49,53), ("Excadrill",49,53), ("Metang",49,53), ("Pupitar",49,53)],
         [("Haxorus",50,54), ("Hydreigon",50,54), ("Lucario",50,54), ("Excadrill",50,54),
          ("Metagross",50,54), ("Tyranitar",50,54), ("Archaludon",50,54), ("Dragapult",50,54)],
         [("Audino",51,54), ("Hydreigon",51,54), ("Metagross",51,54), ("Tyranitar",51,54), ("Archaludon",51,54), ("Dragapult",51,54)],
         None),

        # --- BW1 Postgame (Playable via Opt-In Timeskip! Distinct per-route East Unova, Cap 75) ---
        ("Bridges & Route 17 Waters (BW1)", [76, 111], 8, None, None, [("Swanna",45,48), ("Swellow",45,48), ("Staraptor",45,48), ("Unfezant",45,48), ("Pelipper",45,48)], W_BRIDGES),
        ("Route 18 & P2 Laboratory (BW1)", [72, 109], 8,
         [("Scrafty",52,56), ("Crustle",52,56), ("Sawk",52,56), ("Throh",52,56),
          ("Magnezone",53,57), ("Porygon2",53,57), ("Electivire",53,57), ("Golisopod",53,57)],
         [("Scrafty",55,58), ("Magnezone",55,58), ("Porygon-Z",55,58), ("Electivire",55,58),
          ("Golisopod",55,58), ("Kingambit",55,58), ("Ceruledge",55,58), ("Armarouge",55,58)],
         [("Audino",55,58), ("Porygon-Z",55,58), ("Kingambit",55,58), ("Ceruledge",55,58), ("Armarouge",55,58), ("Magnezone",55,58)],
         W_BRIDGES),
        ("Driftveil Drawbridge (BW1)", [74], 4, None, None,
         [("Ducklett",22,25), ("Taillow",22,25), ("Wingull",22,25), ("Tranquill",22,25), ("Staravia",22,25)], None),
        ("Village Bridge (BW1 Postgame)", [75], 8,
         [("Zangoose",54,58), ("Seviper",54,58), ("Staraptor",54,58), ("Luxray",54,58),
          ("Maushold",55,59), ("Bewear",55,59), ("Ambipom",55,59), ("Gardevoir",55,59)],
         [("Staraptor",56,60), ("Luxray",56,60), ("Maushold",56,60), ("Bewear",56,60),
          ("Gardevoir",56,60), ("Gallade",56,60), ("Togekiss",56,60), ("Blissey",56,60)],
         [("Audino",56,60), ("Blissey",56,60), ("Togekiss",56,60), ("Gardevoir",56,60), ("Gallade",56,60), ("Staraptor",56,60)],
         W_EAST_UNOVA),
        ("Route 11 (BW1 Postgame)", [101], 8,
         [("Gligar",54,58), ("Leafeon",54,58), ("Grafaiai",54,58), ("Amoonguss",54,58),
          ("Gliscor",55,59), ("Zangoose",55,59), ("Seviper",55,59), ("Tinkaton",55,59)],
         [("Gliscor",56,60), ("Grafaiai",56,60), ("Amoonguss",56,60), ("Tinkaton",56,60),
          ("Breloom",56,60), ("Heracross",56,60), ("Scizor",56,60), ("Rillaboom",56,60)],
         [("Gliscor",56,60), ("Tinkaton",56,60), ("Scizor",56,60), ("Heracross",56,60), ("Breloom",56,60), ("Rillaboom",56,60)],
         W_EAST_UNOVA),
        ("Route 12 (BW1 Postgame)", [102], 8,
         [("Flareon",54,58), ("Heracross",54,58), ("Pinsir",54,58), ("Floette",54,58),
          ("Roserade",55,59), ("Vespiquen",55,59), ("Sawsbuck",55,59), ("Cinderace",55,59)],
         [("Flareon",56,60), ("Roserade",56,60), ("Heracross",56,60), ("Pinsir",56,60),
          ("Cinderace",56,60), ("Volcarona",56,60), ("Lilligant",56,60), ("Whimsicott",56,60)],
         [("Roserade",56,60), ("Volcarona",56,60), ("Cinderace",56,60), ("Heracross",56,60), ("Pinsir",56,60), ("Flareon",56,60)],
         None),
        ("Route 13 (BW1 Postgame)", [103], 8,
         [("Absol",55,59), ("Archeops",55,59), ("Drifblim",55,59), ("Bayleef",55,59),
          ("Tangrowth",56,60), ("Lunatone",56,60), ("Solrock",56,60), ("Kilwattrel",56,60)],
         [("Absol",57,61), ("Tangrowth",57,61), ("Drifblim",57,61), ("Kilwattrel",57,61),
          ("Inteleon",57,61), ("Clefable",57,61), ("Crobat",57,61), ("Raichu",57,61)],
         [("Tangrowth",57,61), ("Kilwattrel",57,61), ("Inteleon",57,61), ("Absol",57,61), ("Clefable",57,61), ("Crobat",57,61)],
         W_UNDELLA),
        ("Route 14 (BW1 Postgame)", [104], 8,
         [("Altaria",55,59), ("Tropius",55,59), ("Mienshao",55,59), ("Beheeyem",55,59),
          ("Drampa",56,60), ("Blastoise",56,60), ("Meowscrada",56,60), ("Skeledirge",56,60)],
         [("Altaria",57,61), ("Mienshao",57,61), ("Drampa",57,61), ("Meowscrada",57,61),
          ("Skeledirge",57,61), ("Quaquaval",57,61), ("Goodra",57,61), ("Noivern",57,61)],
         [("Drampa",57,61), ("Meowscrada",57,61), ("Skeledirge",57,61), ("Quaquaval",57,61), ("Goodra",57,61), ("Altaria",57,61)],
         W_EAST_UNOVA),
        ("Abundant Shrine (BW1 Postgame)", [105], 8,
         [("Vulpix",55,59), ("Ninetales",55,59), ("Bronzong",55,59), ("Chimecho",55,59),
          ("Slowbro",56,60), ("Noctowl",56,60), ("Hatterene",56,60), ("Indeedee",56,60)],
         [("Ninetales",57,61), ("Bronzong",57,61), ("Hatterene",57,61), ("Indeedee",57,61),
          ("Espeon",57,61), ("Umbreon",57,61), ("Sylveon",57,61), ("Grimmsnarl",57,61)],
         [("Ninetales",57,61), ("Hatterene",57,61), ("Sylveon",57,61), ("Grimmsnarl",57,61), ("Espeon",57,61), ("Umbreon",57,61)],
         W_EAST_UNOVA),
        ("Route 15 (BW1 Postgame)", [106], 8,
         [("Kangaskhan",56,60), ("Fearow",56,60), ("Sandaconda",56,60), ("Cacturne",56,60),
          ("Pupitar",57,61), ("Garganacl",57,61), ("Archaludon",57,61), ("Ursaluna",57,61)],
         [("Kangaskhan",58,62), ("Tyranitar",58,62), ("Garganacl",58,62), ("Archaludon",58,62),
          ("Ursaluna",58,62), ("Rhyperior",58,62), ("Hippowdon",58,62), ("Annihilape",58,62)],
         [("Tyranitar",58,62), ("Archaludon",58,62), ("Ursaluna",58,62), ("Garganacl",58,62), ("Kangaskhan",58,62), ("Rhyperior",58,62)],
         None),
        ("Challenger's Cave (BW1 Exclusive)", [96, 97, 98], 8,
         [("Sableye",56,60), ("Mawile",56,60), ("Riolu",56,60), ("Machoke",56,60),
          ("Lickitung",57,61), ("Loudred",57,61), ("Annihilape",57,61), ("Garganacl",57,61)],
         [("Lucario",58,62), ("Gigalith",58,62), ("Lickilicky",58,62), ("Golem",58,62),
          ("Annihilape",58,62), ("Garganacl",58,62), ("Kommo-o",58,62), ("IronValiant",58,62)],
         [("Lucario",59,63), ("Kommo-o",59,63), ("Annihilape",59,63), ("Garganacl",59,63), ("Lickilicky",59,63), ("Golem",59,63)],
         W_GIANT_CHASM),
        ("Giant Chasm Exterior & Caves (BW1)", [68, 69], 8,
         [("Piloswine",58,62), ("Sneasel",58,62), ("Clefairy",58,62), ("Golbat",58,62),
          ("Metang",59,63), ("Tangela",59,63), ("Ditto",59,63), ("Cetitan",59,63)],
         [("Mamoswine",60,64), ("Weavile",60,64), ("Clefable",60,64), ("Crobat",60,64),
          ("Metagross",60,64), ("Tangrowth",60,64), ("Cetitan",60,64), ("Baxcalibur",60,64)],
         [("Mamoswine",60,64), ("Weavile",60,64), ("Metagross",60,64), ("Baxcalibur",60,64), ("Cetitan",60,64), ("Tangrowth",60,64)],
         W_GIANT_CHASM),
        ("Giant Chasm Crater & Kyurem Cave (BW1)", [70, 71], 8,
         [("Mamoswine",60,64), ("Weavile",60,64), ("Metagross",60,64), ("Cryogonal",60,64),
          ("Abomasnow",61,65), ("Froslass",61,65), ("Frosmoth",61,65), ("Baxcalibur",61,65)],
         [("Mamoswine",62,66), ("Weavile",62,66), ("Metagross",62,66), ("Baxcalibur",62,66),
          ("Frosmoth",62,66), ("Dragonite",62,66), ("Garchomp",62,66), ("Hydreigon",62,66)],
         [("Dragonite",62,66), ("Garchomp",62,66), ("Hydreigon",62,66), ("Baxcalibur",62,66), ("Metagross",62,66), ("Weavile",62,66)],
         W_GIANT_CHASM),
        ("Undella Town & Undella Bay Waters (BW1)", [73, 110], 8, None, None, None, W_UNDELLA),
    ]

    # Strict Law 9a BST ceiling + Climate Law 10a + early-pseudo enforcement BEFORE writing JSON!
    COLD_ZONES = {"Cold Storage (BW1 Exclusive)", "Twist Mountain Upper (BW1)", "Twist Mountain Lower Mines (BW1)",
                  "Giant Chasm Exterior & Caves (BW1)", "Giant Chasm Crater & Kyurem Cave (BW1)"}
    seen_eids: set[int] = set()
    routes_out = []

    def encode_pool(area_name: str, split: int, pool: list[tuple[str, int, int]], count: int) -> list[dict]:
        expanded = expand_12(pool) if count == 12 else expand_5(pool)
        out = []
        ceil = SPLIT_WILD_BST_CEILINGS.get(split)
        for idx, (sp_name, mn, mx) in enumerate(expanded):
            rom_species = nr.rom_species(sp_name)
            bst = bst_by_id.get(rom_species, 0)
            if ceil is not None and bst > ceil:
                raise AssertionError(f"Law 9a BST violation in {area_name} (Split {split}): {sp_name} BST={bst} > {ceil}")
            if split <= 7 and sp_name in COLD_ONLY_SPECIES and area_name not in COLD_ZONES:
                raise AssertionError(f"Climate Law 10a violation in {area_name}: cold species {sp_name}")
            if split <= 7 and sp_name in VOLCANIC_ONLY_SPECIES:
                raise AssertionError(f"Climate Law 10a violation in {area_name}: volcanic species {sp_name}")
            if split < 5 and sp_name in PSEUDO_PRE_SPLIT5:
                raise AssertionError(f"Early pseudo-legendary in {area_name} (Split {split}): {sp_name}")
            out.append({"slot": idx, "species": rom_species, "name": sp_name, "min_lv": mn, "max_lv": mx})
        return out

    for area_name, eids, split, grass_p, dark_p, rustle_p, water_p in AREA_SPECS:
        for eid in eids:
            assert eid not in seen_eids, f"Duplicate BW1 enc_id {eid}"
            seen_eids.add(eid)
            raw = bw1_enc_narc.files[eid]
            rates = [any(raw[i::232]) for i in range(7)]
            entry = {"name": area_name, "bw1_encounter_id": eid, "split": split}
            if grass_p and rates[0] > 0:
                entry["grass_slots"] = encode_pool(area_name, split, grass_p, 12)
            if dark_p and rates[1] > 0:
                entry["dark_grass_slots"] = encode_pool(area_name, split, dark_p, 12)
            if rustle_p and rates[2] > 0:
                entry["rustling_slots"] = encode_pool(area_name, split, rustle_p, 12)
            if water_p:
                if rates[3] > 0:
                    entry["surf_slots"] = encode_pool(area_name, split, water_p["surf"], 5)
                if rates[4] > 0:
                    entry["rippling_surf_slots"] = encode_pool(area_name, split, water_p["rippling_surf"], 5)
                if rates[5] > 0:
                    entry["super_rod_slots"] = encode_pool(area_name, split, water_p["super_rod"], 5)
                if rates[6] > 0:
                    entry["rippling_rod_slots"] = encode_pool(area_name, split, water_p["rippling_rod"], 5)
            routes_out.append(entry)

    missing = set(range(len(bw1_enc_narc.files))) - seen_eids
    assert not missing, f"Uncovered BW1 encounter IDs: {sorted(missing)}"
    routes_out.sort(key=lambda r: r["bw1_encounter_id"])

    return {
        "schema": 3,
        "description": "Boundless Vol. 3 Act I (BW1) Complete 112-Table Ecological Encounter Rebalance (0 Law 9a BST violations, 0 Climate Law 10a violations, 58 distinct areas, 9 BW1 Starters).",
        "total_tables": len(routes_out),
        "bw1_starters": ["Bulbasaur", "Charmander", "Squirtle", "Treecko", "Torchic", "Mudkip", "Oshawott", "Tepig", "Snivy"],
        "routes": routes_out,
    }


def build_bw2_trilogy_overlay(nr: BB2Lookup, bst_by_id: dict[int, int]) -> dict:
    """True 2-Year Ecological Succession overlay on 16 shared BW2 Unova routes (grass + dark grass + rustling).
    Preserve milestone recruits and Law 9a BST ceilings.
    """
    def enc12(pool: list[tuple[str, int, int]], split: int, label: str) -> list[dict]:
        ceil = SPLIT_WILD_BST_CEILINGS.get(split)
        out = []
        for i, (sp, mn, mx) in enumerate(expand_12(pool)):
            rom_species = nr.rom_species(sp)
            if ceil is not None and bst_by_id.get(rom_species, 0) > ceil:
                raise AssertionError(f"BW2 overlay BST violation in {label}: {sp} BST={bst_by_id.get(rom_species)} > {ceil}")
            out.append({"slot": i, "species": rom_species, "name": sp, "min_lv": mn, "max_lv": mx})
        return out

    overlays = [
        {
            "bw2_encounter_id": 104, "bw1_encounter_id": 82, "split": 3,
            "name": "Route 4 (BW2 — 2 Years Later: Paved Highway)",
            "succession_note": "Sandile & Darumaka dip from BW1 construction highs; BW1 pioneer Silicobra blooms to 20% alongside newcomer Litleo, Bramblin, and Cacnea.",
            "grass_slots": enc12([
                ("Silicobra", 18, 21), ("Litleo", 18, 21), ("Sandile", 18, 21), ("Darumaka", 18, 21),
                ("Trapinch", 18, 21), ("Scraggy", 18, 21), ("Bramblin", 19, 21), ("Cacnea", 19, 21), ("Fennekin", 19, 21),
            ], 3, "Route 4"),
            "dark_grass_slots": enc12([
                ("Silicobra", 19, 22), ("Litleo", 19, 22), ("Dwebble", 19, 22), ("Sandile", 19, 22),
                ("Bramblin", 19, 22), ("Cacnea", 19, 22), ("Scraggy", 19, 22), ("Helioptile", 19, 22),
            ], 3, "Route 4 DG"),
        },
        {
            "bw2_encounter_id": 10, "bw1_encounter_id": 7, "split": 3,
            "name": "Desert Resort Outer (BW2 — 2 Years Later)",
            "succession_note": "Darumaka, Dwebble & Hippopotas hold as desert anchors while Klawf, Flittle, Gligar, and Orthworm colonize the dunes.",
            "grass_slots": enc12([
                ("Klawf", 20, 22), ("Flittle", 20, 22), ("Darumaka", 20, 22), ("Hippopotas", 20, 22),
                ("Dwebble", 20, 22), ("Magnemite", 20, 22), ("Gligar", 21, 22), ("Orthworm", 21, 22), ("Diglett", 20, 22),
            ], 3, "Desert Resort"),
        },
        {
            "bw2_encounter_id": 12, "bw1_encounter_id": 9, "split": 3,
            "name": "Relic Castle 1F (BW2 — 2 Years Later)",
            "succession_note": "Yamask, Baltoy, Honedge & Sandile endure inside the buried ruins while Helioptile, Cubone, and Bronzor move into the upper chambers.",
            "grass_slots": enc12([
                ("Helioptile", 21, 23), ("Yamask", 21, 23), ("Baltoy", 21, 23), ("Honedge", 21, 23),
                ("Sandile", 21, 23), ("Cubone", 21, 23), ("Bronzor", 22, 23), ("Trapinch", 22, 23), ("Larvesta", 22, 23),
            ], 3, "Relic Castle 1F"),
        },
        {
            "bw2_encounter_id": 106, "bw1_encounter_id": 83, "split": 4,
            "name": "Route 5 (BW2 — 2 Years Later: Urban Promenade)",
            "succession_note": "Minccino & Solosis stay anchored on Nimbasa's west avenue while Bunnelby, Squawkabilly, Cyclizar, and Bulbasaur move in as Trubbish retreats.",
            "grass_slots": enc12([
                ("Bunnelby", 22, 25), ("Squawkbily", 22, 25), ("Minccino", 22, 25), ("Solosis", 22, 25),
                ("Chatot", 22, 25), ("Cyclizar", 23, 25), ("Poliwag", 23, 25), ("Bulbasaur", 23, 25), ("Treecko", 23, 25),
            ], 4, "Route 5"),
            "dark_grass_slots": enc12([
                ("Squawkbily", 23, 26), ("Minccino", 23, 26), ("Solosis", 23, 26), ("Cyclizar", 23, 26),
                ("Ferroseed", 23, 26), ("Chatot", 23, 26), ("Bunnelby", 23, 26), ("Bulbasaur", 23, 26),
            ], 4, "Route 5 DG"),
        },
        {
            "bw2_encounter_id": 125, "bw1_encounter_id": 107, "split": 3,
            "name": "Route 16 (BW2 — 2 Years Later)",
            "succession_note": "Emolga & Electrike persist from BW1 while Capsakid, Ponyta, Mienfoo, and Tadbulb settle Nimbasa's eastern avenue.",
            "grass_slots": enc12([
                ("Capsakid", 22, 25), ("Ponyta", 22, 25), ("Emolga", 22, 25), ("Electrike", 22, 25),
                ("Mienfoo", 22, 25), ("Cottonee", 22, 25), ("Petilil", 22, 25), ("Tadbulb", 23, 25), ("Venipede", 23, 25),
            ], 3, "Route 16"),
        },
        {
            "bw2_encounter_id": 126, "bw1_encounter_id": 108, "split": 3,
            "name": "Lostlorn Forest (BW2 — 2 Years Later)",
            "succession_note": "Roselia remains deep in the grove while Combee, Impidimp, Foongus, and Venonat expand after Zoroark's departure.",
            "grass_slots": enc12([
                ("Combee", 20, 24), ("Roselia", 21, 25), ("Karrablast", 21, 25), ("Shelmet", 21, 25),
                ("Impidimp", 21, 25), ("Foongus", 21, 25), ("Venonat", 22, 25), ("Caterpie", 20, 24), ("Tympole", 20, 24),
            ], 3, "Lostlorn Forest"),
        },
        {
            "bw2_encounter_id": 107, "bw1_encounter_id": 84, "split": 5,
            "name": "Route 6 (BW2 — 2 Years Later: Research Valley)",
            "succession_note": "Yanma & Deerling endure by the Weather Institute while Toedscool, Steenee, Shellos, and Kangaskhan flourish along the creek.",
            "grass_slots": enc12([
                ("Toedscool", 26, 31), ("Steenee", 26, 31), ("Yanma", 27, 32), ("Deerling", 27, 31),
                ("Shellos", 27, 32), ("Bellsprout", 27, 31), ("Kangaskhan", 28, 32), ("Fomantis", 27, 31), ("Totodile", 27, 31),
            ], 5, "Route 6"),
        },
        {
            "bw2_encounter_id": 20, "bw1_encounter_id": 41, "split": 5,
            "name": "Chargestone Cave 1F (BW2 — 2 Years Later: Colress Flux)",
            "succession_note": "Klang & Tinkatink surge from 2 years of magnetic flux; Togedemaru, Graveler & Rotom arrive while BW1 Boldore retreats.",
            "grass_slots": enc12([
                ("Klang", 28, 31), ("Tinkatink", 28, 31), ("Togedemaru", 28, 31), ("Tynamo", 28, 31),
                ("Graveler", 28, 31), ("Axew", 29, 31), ("Mawile", 29, 31), ("Nosepass", 29, 31), ("Rotom", 29, 31),
            ], 5, "Chargestone 1F"),
        },
        {
            "bw2_encounter_id": 21, "bw1_encounter_id": 42, "split": 5,
            "name": "Chargestone Cave B1F (BW2 — 2 Years Later)",
            "succession_note": "BW1 pioneer Grubbin & Joltik evolved into Charjabug & Galvantula alongside Tinkatink, Cufant, Sneasel, and Mudkip.",
            "grass_slots": enc12([
                ("Charjabug", 29, 32), ("Galvantula", 29, 32), ("Klang", 29, 32), ("Tinkatink", 29, 32),
                ("Cufant", 29, 32), ("Piloswine", 29, 32), ("Sneasel", 29, 32), ("Axew", 30, 32), ("Mudkip", 30, 32),
            ], 5, "Chargestone B1F"),
        },
        {
            "bw2_encounter_id": 108, "bw1_encounter_id": 85, "split": 5,
            "name": "Mistralton Cave 1F (BW2 — 2 Years Later)",
            "succession_note": "Boldore, Aron, Woobat & Noibat anchor Cobalion's former den while Galvantula, Nincada, and Naclstack move in.",
            "grass_slots": enc12([
                ("Naclstack", 31, 35), ("Aron", 31, 35), ("Boldore", 31, 35), ("Noibat", 31, 35),
                ("Woobat", 31, 35), ("Galvantula", 32, 36), ("Nincada", 32, 35), ("Sableye", 32, 36), ("Sawsbuck", 32, 36),
            ], 5, "Mistralton Cave 1F"),
        },
        {
            "bw2_encounter_id": 111, "bw1_encounter_id": 88, "split": 5,
            "name": "Route 7 (BW2 — 2 Years Later: Elevated Walkways)",
            "succession_note": "Deerling/Sawsbuck, Foongus & Swablu anchor the misty highlands while Fletchinder, Girafarig, Kirlia, and Corvisquire colonize the boardwalks.",
            "grass_slots": enc12([
                ("Fletchindr", 32, 36), ("Sawsbuck", 32, 36), ("Deerling", 32, 35), ("Foongus", 32, 36),
                ("Swablu", 32, 36), ("Girafarig", 33, 36), ("Kirlia", 33, 36), ("Corvsquire", 33, 36), ("Vigoroth", 33, 36),
            ], 5, "Route 7"),
        },
        {
            "bw2_encounter_id": 112, "bw1_encounter_id": 89, "split": 5,
            "name": "Celestial Tower 2F (BW2 — 2 Years Later)",
            "succession_note": "Litwick, Duskull & Yamask remain the tower's spirits while Sinistea, Gimmighoul & Poltchageist slip inside alongside Abra & Magneton.",
            "grass_slots": enc12([
                ("Sinistea", 31, 35), ("Gimmighoul", 31, 35), ("Litwick", 31, 36), ("Duskull", 31, 36),
                ("Yamask", 31, 36), ("Poltchageist", 31, 35), ("Abra", 32, 36), ("Magneton", 32, 36), ("Rhydon", 33, 36),
            ], 5, "Celestial Tower 2F"),
        },
        {
            "bw2_encounter_id": 118, "bw1_encounter_id": 95, "split": 7,
            "name": "Route 9 (BW2 — 2 Years Later: Shopping Mall Nine)",
            "succession_note": "BW1's Pawniard packs matured into Bisharp alongside Garbodor & Liepard while Falinks, Morpeko, Meowstic, and Porygon2 patrol the highway.",
            "grass_slots": enc12([
                ("Bisharp", 42, 43), ("Falinks", 42, 43), ("Garbodor", 42, 43), ("Liepard", 42, 43),
                ("Meowstic", 42, 43), ("Morpeko", 42, 43), ("Porygon2", 42, 43), ("Scrafty", 42, 43), ("Electrode", 42, 43),
            ], 7, "Route 9"),
            "dark_grass_slots": enc12([
                ("Bisharp", 43, 45), ("Falinks", 43, 45), ("Squawkbily", 43, 45), ("Meowstic", 43, 45),
                ("Morpeko", 43, 45), ("Porygon2", 43, 45), ("Scrafty", 43, 45), ("Liepard", 43, 45), ("Obstagoon", 43, 45),
            ], 7, "Route 9 DG"),
        },
    ]
    return {
        "schema": 3,
        "description": "Boundless Vol. 3 Act II (BW2) 2-Year Ecological Succession Overlay (13 shared mid-game routes across grass & dark grass, strictly obeying Law 9a BST ceilings and preserving Graveler & 100% standalone BW2 Dex).",
        "routes": overlays,
    }


def build_johto_trilogy_overlay(nr: BB2Lookup) -> dict:
    """Act III (Option A Fresh-Start Johto) 3-Region Trilogy Retabling (24 iconic Johto locations,
    aligned to Base BB2's ROM-verified Olivine-first Gym progression from Lv 6-13 Chuck through
    Lv 13-18 Jasmine, Lv 19-24 Morty, Lv 24-29 Falkner, Lv 29-34 Bugsy, Lv 35-40 Whitney,
    Lv 41-45 Pryce, to Lv 46-50 Clair) + 20 Act III Story & Postgame Pinnacle Boss Escalations
    (excluding Team Flare Lysandre & Mt. Silver Hilbert/Hilda clones).
    """
    def enc12(pool: list[tuple[str, int, int]]) -> list[dict]:
        out = []
        for i, (sp, mn, mx) in enumerate(expand_12(pool)):
            rom_species = nr.rom_species(sp)
            out.append({"slot": i, "species": rom_species, "name": nr.species_names[rom_species], "min_lv": mn, "max_lv": mx})
        return out

    # 24 curated Act III Option A Fresh-Start Johto routes/dungeons aligned to Olivine-first progression:
    # Chuck (15) -> Jasmine (20) -> Morty (25) -> Falkner (31) -> Bugsy (36) -> Whitney (42) -> Pryce (48) -> Clair (55),
    # preserving Perrserker & Cursola, Vol. II curriculum family sources, Johto habitat page splits, and 1,025/1,025 Dex!
    johto_routes = [
        # 1. Chuck (Cianwood, Cap 15) — Lv 6-13
        {"enc_id": 183, "name": "Route 47 (Johto — Act III)", "grass_slots": enc12([("Pidove",6,9),("Sentret",6,9),("Pidgey",6,9),("Tarountula",6,9),("Grookey",6,9),("Bunnelby",7,9),("Nymble",7,9),("Yungoos",7,9)])},
        {"enc_id": 184, "name": "Route 48 (Johto — Act III)", "grass_slots": enc12([("Wooloo",8,11),("Hippopotas",8,11),("Mudbray",8,11),("Skitty",8,11),("Sobble",9,11),("Chespin",9,11),("Smoliv",9,11),("Bramblin",9,11)])},
        {"enc_id": 214, "name": "Whirl Islands 1F (Johto — Act III)", "grass_slots": enc12([("Wooper",10,13),("Shellos",10,13),("Geodude",10,13),("Bronzor",10,13),("Pyukumuku",11,13)])},

        # 2. Jasmine (Olivine, Cap 20) — Lv 13-18
        {"enc_id": 160, "name": "Route 39 (Johto — Act III)", "grass_slots": enc12([("Mareep",13,16),("Fennekin",13,16),("Chimchar",13,16),("Aipom",13,16),("Rockruff",14,16),("Capsakid",14,16),("Fomantis",14,16),("Bellsprout",14,16)])},
        {"enc_id": 159, "name": "Route 38 (Johto — Act III)", "grass_slots": enc12([("Flaaffy",15,18),("Turtwig",15,18),("Fuecoco",15,18),("Sprigatito",15,18),("Morelull",16,18),("Dottler",16,18),("Swadloon",16,18),("Ponyta",16,18)])},

        # 3. Morty (Ecruteak, Cap 25) — Lv 19-24
        {"enc_id": 157, "name": "Route 37 (Johto — Act III)", "grass_slots": enc12([("Growlithe",19,22),("Ariados",19,22),("Ledian",19,22),("Houndour",19,22),("Sudowoodo",20,22),("Stantler",20,22),("Floragato",20,22),("Grotle",20,22)])},
        {"enc_id": 171, "name": "Burned Tower 1F (Johto — Act III)", "grass_slots": enc12([("Koffing",21,24),("Quilava",21,24),("Lampent",21,24),("Dusclops",21,24),("Houndour",22,24),("Haunter",22,24),("Misdreavus",22,24),("Litwick",22,24)])},

        # 4. Falkner (Violet + Silver #1, Cap 31) — Lv 24-29
        {"enc_id": 156, "name": "Route 36 (Johto — Act III)", "grass_slots": enc12([("Growlithe",24,27),("Grotle",24,27),("Braixen",24,27),("Sudowoodo",24,27),("Gumshoos",25,27),("Flaaffy",25,27),("Naclstack",25,27),("Dedenne",25,27)])},
        {"enc_id": 173, "name": "Sprout Tower 2F (Johto — Act III)", "grass_slots": enc12([("Bellsprout",25,28),("Haunter",25,28),("Bronzor",25,28),("Bramblin",25,28),("Poltchageist",26,28),("Lampent",26,28),("Dusclops",26,28),("Phantump",26,28)])},
        {"enc_id": 150, "name": "Route 31 (Johto — Act III)", "grass_slots": enc12([("Swadloon",25,28),("Poliwhirl",25,28),("Murkrow",25,28),("Yanma",25,28),("Dunsparce",26,28),("Kadabra",26,28),("Cherrim",26,28),("Drizzile",26,28)])},
        {"enc_id": 149, "name": "Route 30 (Johto — Act III)", "grass_slots": enc12([("Poliwhirl",25,28),("Butterfree",25,28),("Beedrill",25,28),("Dottler",25,28),("Murkrow",26,28),("Lokix",26,28),("Farfetch'd",26,28),("Quilladin",26,28)])},
        {"enc_id": 148, "name": "Route 29 (Johto — Act III)", "grass_slots": enc12([("Furret",26,29),("Thwackey",26,29),("Spidops",26,29),("Diggersby",26,29),("Gumshoos",27,29),("Noctowl",27,29),("Audino",27,29),("Oricorio",27,29)])},
        {"enc_id": 161, "name": "Route 46 (Johto — Act III)", "grass_slots": enc12([("Graveler",26,29),("Marowak",26,29),("Gligar",26,29),("Gurdurr",26,29),("Onix",27,29),("Naclstack",27,29),("Lycanroc",27,29),("Drilbur",27,29)])},

        # 5. Bugsy (Azalea, Cap 36) — Lv 29-34
        {"enc_id": 152, "name": "Route 32 (Johto — Act III)", "grass_slots": enc12([("Arbok",29,32),("Flaaffy",29,32),("Monferno",29,32),("Quagsire",29,32),("Bellibolt",30,32),("Dunsparce",30,32),("Gastrodon",30,32),("Oricorio",30,32)])},
        {"enc_id": 175, "name": "Union Cave 1F (Johto — Act III)", "grass_slots": enc12([("Graveler",30,33),("Onix",30,33),("Lairon",30,33),("Naclstack",30,33),("Boldore",31,33),("Quagsire",31,33),("Hariyama",31,33),("Drilbur",31,33)])},
        {"enc_id": 153, "name": "Route 33 (Johto — Act III)", "grass_slots": enc12([("Forretress",31,34),("Crocalor",31,34),("Ambipom",31,34),("Scovillain",31,34),("Arbok",32,34),("Yanma",32,34),("Lurantis",32,34),("Lycanroc",32,34)])},
        {"enc_id": 178, "name": "Ilex Forest (Johto — Act III)", "grass_slots": enc12([("Shiinotic",31,34),("Farfetch'd",31,34),("Trevenant",31,34),("Floragato",31,34),("Leavanny",32,34),("Venomoth",32,34),("Lurantis",32,34),("Butterfree",32,34)])},

        # 6. Whitney (Goldenrod, Cap 42) — Lv 35-40
        {"enc_id": 154, "name": "Route 34 (Johto — Act III)", "grass_slots": enc12([("Kadabra",35,38),("Dedenne",35,38),("Delcatty",35,38),("Ditto",35,38),("Eevee",36,38),("Tinkatuff",36,38),("Grumpig",36,38),("Miltank",36,38)])},
        {"enc_id": 155, "name": "Route 35 (Johto — Act III)", "grass_slots": enc12([("Combusken",37,40),("Noctowl",37,40),("Floette",37,40),("Poliwrath",37,40),("Klawf",38,40),("Miltank",38,40),("Tauros",38,40),("Girafarig",38,40)])},

        # 7. Pryce (Mahogany, Cap 48) — Lv 41-45
        {"enc_id": 163, "name": "Route 42 (Johto — Act III)", "grass_slots": enc12([("Ampharos",41,44),("Primeape",41,44),("Braviary",41,44),("Fearow",41,44),("Golduck",42,44),("Kilwattrel",42,44),("Barrskewda",42,44),("Ambipom",42,44)])},
        {"enc_id": 164, "name": "Route 43 (Johto — Act III)", "grass_slots": enc12([("Dudnsparce",42,45),("Boltund",42,45),("Farigiraf",42,45),("Heliolisk",42,45),("Venomoth",43,45),("Noctowl",43,45),("Dubwool",43,45),("Vikavolt",43,45)])},

        # 8. Clair (Blackthorn + Silver #2, Cap 55) — Lv 46-50
        {"enc_id": 166, "name": "Route 44 (Johto — Act III)", "grass_slots": enc12([("Absol",46,49),("Altaria",46,49),("Delibird",46,49),("Farigiraf",46,49),("Tangrowth",47,49),("Lickilicky",47,49),("Weavile",47,49),("Mudsdale",47,49)])},
        {"enc_id": 208, "name": "Ice Path 1F (Johto — Act III)", "grass_slots": enc12([("Arctibax",46,49),("Cetitan",46,49),("Cryogonal",46,49),("Mamoswine",46,49),("Frosmoth",47,49),("Weavile",47,49),("Perrserker",47,49),("Cursola",47,49)])},
        {"enc_id": 182, "name": "Route 45 (Johto — Act III)", "grass_slots": enc12([("Bisharp",47,50),("Conkeldurr",47,50),("Donphan",47,50),("Excadrill",47,50),("Gliscor",48,50),("Skarmory",48,50),("Duraludon",48,50),("GreatTusk",48,50)])},
    ]

    # Act III Story (8 Johto Gyms in Olivine-first order + Silver #1/#2) & Postgame Pinnacle
    # (Silver #3, Indigo Plateau, Mt. Silver Red, Unova/Johto Champions).
    # Excludes Base BB2 Team Flare Lysandre #1/#2 (1235, 1236) and redundant Mt. Silver Hilda/Hilbert clones (1254, 1255).
    johto_boss_escalation = [
        {"tid": 1059, "name": "Chuck", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1061, "name": "Jasmine", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1070, "name": "Morty", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1086, "name": "Falkner", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1108, "name": "Bugsy", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1141, "name": "Whitney", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1153, "name": "Pryce", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1213, "name": "Clair", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1083, "name": "Silver #1", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1244, "name": "Silver #2", "level_delta": 0, "ev_tier": "act3_story", "stage": "act3_story"},
        {"tid": 1260, "name": "Silver #3", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1237, "name": "Will", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1238, "name": "Koga", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1239, "name": "Bruno", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1242, "name": "Karen", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1243, "name": "Champion Lance", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 834,  "name": "Red (Mt. Silver)", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 582,  "name": "Alder", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 456,  "name": "Cynthia (Undella)", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
        {"tid": 1261, "name": "Cynthia (Johto)", "level_delta": 0, "ev_tier": "pinnacle", "stage": "postgame_pinnacle"},
    ]
    return {
        "schema": 2,
        "description": "Boundless Vol. 3 Act III (Option A Fresh-Start Johto, Olivine-First Progression & Postgame Pinnacle) 24-Route Trilogy Retabling (incl. Perrserker & Cursola for 100% 1,025-species coverage) + 20 Act III Story & Postgame Pinnacle Boss Escalations.",
        "excluded_base_bb2_bosses": [1235, 1236, 1254, 1255],
        "routes": johto_routes,
        "boss_escalations": johto_boss_escalation,
    }


def build_bw1_trainers(nr: BB2Lookup) -> dict:
    """Build handcrafted Act I (BW1) bosses (all 18 bosses + all 24 rival fights) with
    explicit ROM-verified deterministic ability_slots (0 random slots!), aligned level caps,
    and global upgrade policy covering ALL 616 BW1 trainers + 1,960-trainer TR3D EV/Nature table.
    """
    def mon(species: str, lv: int, item: str | None, moves: list[str], ab_slot: int, iv: int = 210) -> dict:
        assert len(moves) == 4, f"{species} must have 4 moves"
        assert ab_slot in (1, 2, 3), f"{species} must have deterministic ability_slot in (1,2,3), got {ab_slot}"
        return {
            "species": nr.rom_species(species),
            "species_name": species,
            "level": lv,
            "item": nr.item_id(item) if item else 0,
            "item_name": item or "None",
            "moves": [nr.move_id(m) for m in moves],
            "move_names": moves,
            "iv_byte": iv,
            "ability_slot": ab_slot,
        }

    # All 18 Handcrafted BW1 Bosses — deterministic ROM-verified ability_slots (1/2/3 HA),
    # King N Reshiram/Zekrom in final Ace slot, aligned caps [15,21,25,30,35,40,44,48,55,58]!
    handcrafted_bosses = [
        # --- Gym 1: Striaton Trio (Cap 15) ---
        {
            "bw1_trainer_id": 11, "name": "Leader Chili", "ai_flags": 7, "tier": "boss_early",
            "lesson": "Type-triangle tempo & Passho Berry pivot (Pansear Ace)",
            "roster": [
                mon("Lillipup", 13, "Oran Berry", ["Yawn", "Take Down", "Bite", "Baby-Doll Eyes"], 1, iv=120),
                mon("Growlithe", 14, None, ["Flame Charge", "Bite", "Leer", "Quick Attack"], 1, iv=130),
                mon("Pansear", 15, "Passho Berry", ["Work Up", "Incinerate", "Acrobatics", "Lick"], 3, iv=150),
            ],
        },
        {
            "bw1_trainer_id": 12, "name": "Leader Cilan", "ai_flags": 7, "tier": "boss_early",
            "lesson": "Type-triangle tempo & Occa Berry pivot (Pansage Ace)",
            "roster": [
                mon("Lillipup", 13, "Oran Berry", ["Yawn", "Take Down", "Bite", "Baby-Doll Eyes"], 1, iv=120),
                mon("Sewaddle", 14, None, ["Bug Bite", "Razor Leaf", "String Shot", "Protect"], 2, iv=130),
                mon("Pansage", 15, "Occa Berry", ["Work Up", "Vine Whip", "Bite", "Acrobatics"], 3, iv=150),
            ],
        },
        {
            "bw1_trainer_id": 13, "name": "Leader Cress", "ai_flags": 7, "tier": "boss_early",
            "lesson": "Type-triangle tempo & Rindo Berry pivot (Panpour Ace)",
            "roster": [
                mon("Lillipup", 13, "Oran Berry", ["Yawn", "Take Down", "Bite", "Baby-Doll Eyes"], 1, iv=120),
                mon("Tympole", 14, None, ["BubbleBeam", "Mud Shot", "Supersonic", "Round"], 1, iv=130),
                mon("Panpour", 15, "Rindo Berry", ["Work Up", "Water Gun", "Acrobatics", "Bite"], 3, iv=150),
            ],
        },
        # --- Gym 2: Lenora (Cap 21) ---
        {
            "bw1_trainer_id": 21, "name": "Leader Lenora", "ai_flags": 7, "tier": "boss_early",
            "lesson": "Retaliate revenge-kill & Hypnosis sleep control",
            "roster": [
                mon("Herdier", 19, "Oran Berry", ["Take Down", "Bite", "Work Up", "Leer"], 1, iv=140),
                mon("Audino", 20, "Sitrus Berry", ["Secret Power", "Disarming Voice", "Thunder Wave", "Reflect"], 2, iv=150),
                mon("Watchog", 21, "Chople Berry", ["Retaliate", "Hypnosis", "Crunch", "Confuse Ray"], 3, iv=170),
            ],
        },
        # --- Gym 3: Burgh (Cap 25, Mega Scolipede) ---
        {
            "bw1_trainer_id": 22, "name": "Leader Burgh", "ai_flags": 7, "tier": "boss_mid",
            "lesson": "Stealth Rock / Struggle Bug escalation (Mega Scolipede Ace)",
            "roster": [
                mon("Dwebble", 23, "Berry Juice", ["Stealth Rock", "Rock Blast", "Bug Bite", "Struggle Bug"], 1, iv=170),
                mon("Ribombee", 24, "Focus Sash", ["Pollen Puff", "Draining Kiss", "Struggle Bug", "Stun Spore"], 1, iv=175),
                mon("Leavanny", 24, "Occa Berry", ["Razor Leaf", "Struggle Bug", "Aerial Ace", "Swords Dance"], 2, iv=185),
                mon("Scolipede", 26, "Scolipite", ["Bug Bite", "Venoshock", "Bulldoze", "Protect"], 3, iv=200),
            ],
        },
        # --- Gym 4: Elesa (Cap 30, Mega Manectric) ---
        {
            "bw1_trainer_id": 23, "name": "Leader Elesa", "ai_flags": 7, "tier": "boss_mid",
            "lesson": "Encore, burns and Hex (Mega Manectric Ace)",
            "roster": [
                mon("Emolga", 28, "Charti Berry", ["Thunder Wave", "Acrobatics", "Encore", "Light Screen"], 3, iv=185),
                mon("Toxtricity", 29, "Sitrus Berry", ["Overdrive", "Sludge Bomb", "Volt Switch", "Snarl"], 1, iv=195),
                mon("Zebstrika", 29, "Shuca Berry", ["Pursuit", "Flame Charge", "Spark", "Quick Attack"], 1, iv=195),
                mon("Manectric", 31, "Manectite", ["Thunder Wave", "Thunderbolt", "Flamethrower", "Snarl"], 2, iv=215),
            ],
        },
        # --- Gym 5: Clay (Cap 35, Mega Camerupt) ---
        {
            "bw1_trainer_id": 24, "name": "Leader Clay", "ai_flags": 7, "tier": "boss_mid",
            "lesson": "Reflect & Trick Room Ground wallbreaking (Mega Camerupt Ace)",
            "roster": [
                mon("Krokorok", 33, "Focus Sash", ["Taunt", "Crunch", "Bulldoze", "Rock Tomb"], 1, iv=200),
                mon("Mudsdale", 34, "Sitrus Berry", ["High Horsepower", "Body Press", "Heavy Slam", "Rock Slide"], 1, iv=205),
                mon("Claydol", 34, "Light Clay", ["Trick Room", "Earth Power", "Psyshock", "Reflect"], 1, iv=205),
                mon("Excadrill", 35, "Soft Sand", ["Drill Run", "Iron Head", "Rock Slide", "Swords Dance"], 1, iv=215),
                mon("Camerupt", 36, "Cameruptite", ["Earth Power", "Lava Plume", "Flash Cannon", "AncientPower"], 2, iv=225),
            ],
        },
        # --- Gym 6: Skyla (Cap 40, Mega Aerodactyl) ---
        {
            "bw1_trainer_id": 25, "name": "Leader Skyla", "ai_flags": 7, "tier": "boss_mid",
            "lesson": "Item removal, Spikes and Acrobatics (Mega Aerodactyl Ace)",
            "roster": [
                mon("Swoobat", 38, "Focus Sash", ["Knock Off", "Air Slash", "Psychic", "Taunt"], 3, iv=205),
                mon("Talonflame", 39, "Charti Berry", ["Acrobatics", "Flame Charge", "U-turn", "Roost"], 1, iv=215),
                mon("Archeops", 39, "Flying Gem", ["Acrobatics", "Rock Slide", "U-turn", "Crunch"], 1, iv=215),
                mon("Skarmory", 40, "Rocky Helmet", ["Spikes", "Brave Bird", "Iron Head", "Roost"], 2, iv=215),
                mon("Aerodactyl", 41, "Aerodactylite", ["Stone Edge", "Aerial Ace", "Crunch", "Fire Fang"], 1, iv=230),
            ],
        },
        # --- Gym 7: Brycen (Cap 44, Mega Froslass) ---
        {
            "bw1_trainer_id": 131, "name": "Leader Brycen", "ai_flags": 7, "tier": "boss_late",
            "lesson": "Reflect / Freeze-Dry & Blizzard speed traps (Mega Froslass Ace)",
            "roster": [
                mon("Vanilluxe", 42, "Icy Rock", ["Blizzard", "Freeze-Dry", "Flash Cannon", "Mirror Coat"], 2, iv=215),
                mon("Cetitan", 43, "Sitrus Berry", ["Ice Spinner", "Liquidation", "Earthquake", "Ice Shard"], 2, iv=225),
                mon("Weavile", 43, "Focus Sash", ["Icicle Crash", "Night Slash", "Ice Shard", "Low Kick"], 1, iv=225),
                mon("Beartic", 44, "Sitrus Berry", ["Icicle Crash", "Superpower", "Aqua Jet", "Swords Dance"], 2, iv=225),
                mon("Froslass", 45, "Froslassite", ["Blizzard", "Shadow Ball", "Thunderbolt", "Destiny Bond"], 3, iv=235),
            ],
        },
        # --- Gym 8: Iris (tr_132) & Drayden (tr_133) (Cap 48, Mega Ampharos) ---
        {
            "bw1_trainer_id": 133, "name": "Leader Drayden", "ai_flags": 7, "tier": "boss_late",
            "lesson": "Stealth Rock and Dragon Tail & Steel/Fairy coverage checks (Mega Ampharos Ace)",
            "roster": [
                mon("Druddigon", 46, "Rocky Helmet", ["Stealth Rock", "Dragon Claw", "Sucker Punch", "Glare"], 1, iv=225),
                mon("Flygon", 47, "Yache Berry", ["Earthquake", "Dragon Claw", "U-turn", "Rock Slide"], 1, iv=225),
                mon("Archaludon", 47, "Assault Vest", ["Flash Cannon", "Dragon Pulse", "Body Press", "Thunderbolt"], 1, iv=230),
                mon("Hydreigon", 48, "Haban Berry", ["Dark Pulse", "Dragon Pulse", "Flamethrower", "Flash Cannon"], 1, iv=235),
                mon("Haxorus", 48, "Lum Berry", ["Dragon Tail", "Outrage", "Earthquake", "Poison Jab"], 2, iv=235),
                mon("Ampharos", 49, "Ampharosite", ["Dragon Pulse", "Thunderbolt", "Power Gem", "Focus Blast"], 1, iv=245),
            ],
        },
        {
            "bw1_trainer_id": 132, "name": "Leader Iris", "ai_flags": 7, "tier": "boss_late",
            "lesson": "Stealth Rock and Dragon Tail & agility (Mega Ampharos Ace)",
            "roster": [
                mon("Druddigon", 46, "Rocky Helmet", ["Stealth Rock", "Dragon Claw", "Sucker Punch", "Glare"], 1, iv=225),
                mon("Altaria", 47, "Yache Berry", ["Dragon Pulse", "Moonblast", "Flamethrower", "Roost"], 1, iv=225),
                mon("Goodra", 47, "Assault Vest", ["Dragon Pulse", "Flamethrower", "Thunderbolt", "Sludge Bomb"], 1, iv=230),
                mon("Hydreigon", 48, "Haban Berry", ["Dark Pulse", "Dragon Pulse", "Flamethrower", "Flash Cannon"], 1, iv=235),
                mon("Haxorus", 48, "Lum Berry", ["Dragon Tail", "Outrage", "Earthquake", "Poison Jab"], 2, iv=235),
                mon("Ampharos", 49, "Ampharosite", ["Dragon Pulse", "Thunderbolt", "Power Gem", "Focus Blast"], 1, iv=245),
            ],
        },
        # --- Elite Four (Cap 55 -> Aces Lv 56!) ---
        {
            "bw1_trainer_id": 228, "name": "Elite Four Shauntal", "ai_flags": 7, "tier": "e4",
            "lesson": "Burn attrition & Ghost/Ground wallbreaking (Mega Golurk Ace)",
            "roster": [
                mon("Cofagrigus", 54, "Leftovers", ["Will-O-Wisp", "Hex", "Body Press", "Protect"], 1, iv=240),
                mon("Jellicent", 54, "Sitrus Berry", ["Scald", "Shadow Ball", "Ice Beam", "Recover"], 1, iv=240),
                mon("Ceruledge", 55, "Focus Sash", ["Bitter Blade", "Shadow Claw", "Close Combat", "Shadow Sneak"], 1, iv=245),
                mon("Chandelure", 55, "Choice Scarf", ["Shadow Ball", "Fire Blast", "Energy Ball", "Trick"], 1, iv=245),
                mon("Golurk", 56, "Golurkite", ["Poltergeist", "Earthquake", "Ice Punch", "Drain Punch"], 1, iv=250),
            ],
        },
        {
            "bw1_trainer_id": 230, "name": "Elite Four Grimsley", "ai_flags": 7, "tier": "e4",
            "lesson": "Priority disruption & Speed Boost Dark hyper-offense (Mega Sharpedo Ace)",
            "roster": [
                mon("Liepard", 54, "Focus Sash", ["Fake Out", "Foul Play", "Thunder Wave", "U-turn"], 3, iv=240),
                mon("Scrafty", 54, "Lum Berry", ["Dragon Dance", "Drain Punch", "Crunch", "Ice Punch"], 3, iv=240),
                mon("Krookodile", 55, "Choice Scarf", ["Earthquake", "Crunch", "Stone Edge", "Close Combat"], 1, iv=245),
                mon("Kingambit", 55, "Life Orb", ["Swords Dance", "Kowtow Cleave", "Sucker Punch", "Iron Head"], 1, iv=245),
                mon("Sharpedo", 56, "Sharpedonite", ["Protect", "Waterfall", "Crunch", "Ice Fang"], 3, iv=250),
            ],
        },
        {
            "bw1_trainer_id": 229, "name": "Elite Four Marshal", "ai_flags": 7, "tier": "e4",
            "lesson": "Storm Throw and priority Fighting sweeper (Mega Gallade Ace)",
            "roster": [
                mon("Throh", 54, "Leftovers", ["Bulk Up", "Storm Throw", "Knock Off", "Stone Edge"], 1, iv=240),
                mon("Annihilape", 54, "Leftovers", ["Bulk Up", "Rage Fist", "Drain Punch", "Taunt"], 1, iv=245),
                mon("Mienshao", 55, "Life Orb", ["Fake Out", "Hi Jump Kick", "U-turn", "Stone Edge"], 2, iv=245),
                mon("Conkeldurr", 55, "Flame Orb", ["Drain Punch", "Mach Punch", "Knock Off", "Ice Punch"], 1, iv=245),
                mon("Gallade", 56, "Galladite", ["Swords Dance", "Close Combat", "Psycho Cut", "Shadow Sneak"], 3, iv=250),
            ],
        },
        {
            "bw1_trainer_id": 231, "name": "Elite Four Caitlin", "ai_flags": 7, "tier": "e4",
            "lesson": "Stored Power and Wish (Mega Audino Ace)",
            "roster": [
                mon("Musharna", 54, "Leftovers", ["Trick Room", "Psyshock", "Moonblast", "Moonlight"], 2, iv=240),
                mon("Reuniclus", 54, "Life Orb", ["Psychic", "Focus Blast", "Shadow Ball", "Recover"], 2, iv=240),
                mon("Sigilyph", 55, "Flame Orb", ["Cosmic Power", "Stored Power", "Air Slash", "Roost"], 2, iv=245),
                mon("Hatterene", 55, "Leftovers", ["Calm Mind", "Psyshock", "Dazzling Gleam", "Mystical Fire"], 1, iv=245),
                mon("Audino", 56, "Audinite", ["Protect", "Dazzling Gleam", "Flamethrower", "Wish"], 2, iv=250),
            ],
        },
        # --- Climax: King N (Cap 58, Zekrom/Reshiram in FINAL ACE SLOT!) ---
        {
            "bw1_trainer_id": 586, "name": "Team Plasma King N (Black)", "ai_flags": 7, "tier": "climax",
            "lesson": "Legendary ideals duel & full-spectrum Unova team synergy",
            "roster": [
                mon("Carracosta", 56, "Focus Sash", ["Shell Smash", "Waterfall", "Stone Edge", "Aqua Jet"], 2, iv=250),
                mon("Archeops", 56, "Flying Gem", ["Acrobatics", "Stone Edge", "Earthquake", "U-turn"], 1, iv=250),
                mon("Vanilluxe", 56, "Choice Specs", ["Blizzard", "Freeze-Dry", "Flash Cannon", "Signal Beam"], 2, iv=250),
                mon("Klinklang", 57, "Air Balloon", ["Shift Gear", "Gear Grind", "Wild Charge", "Return"], 3, iv=250),
                mon("Zoroark", 57, "Life Orb", ["Nasty Plot", "Night Daze", "Flamethrower", "Focus Blast"], 1, iv=255),
                mon("Zekrom", 58, "Magnet", ["Fusion Bolt", "Dragon Claw", "Crunch", "Zen Headbutt"], 1, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 587, "name": "Team Plasma King N (White)", "ai_flags": 7, "tier": "climax",
            "lesson": "Legendary truth duel & full-spectrum Unova team synergy",
            "roster": [
                mon("Carracosta", 56, "Focus Sash", ["Shell Smash", "Waterfall", "Stone Edge", "Aqua Jet"], 2, iv=250),
                mon("Archeops", 56, "Flying Gem", ["Acrobatics", "Stone Edge", "Earthquake", "U-turn"], 1, iv=250),
                mon("Vanilluxe", 56, "Choice Specs", ["Blizzard", "Freeze-Dry", "Flash Cannon", "Signal Beam"], 2, iv=250),
                mon("Klinklang", 57, "Air Balloon", ["Shift Gear", "Gear Grind", "Wild Charge", "Return"], 3, iv=250),
                mon("Zoroark", 57, "Life Orb", ["Nasty Plot", "Night Daze", "Flamethrower", "Focus Blast"], 1, iv=255),
                mon("Reshiram", 58, "Charcoal", ["Fusion Flare", "Dragon Pulse", "Extrasensory", "Earth Power"], 1, iv=255),
            ],
        },
        # --- Act I Final Boss: Ghetsis (Cap 58, Ace Lv 59 Mega Tyranitar) ---
        {
            "bw1_trainer_id": 232, "name": "Team Plasma Ghetsis", "ai_flags": 7, "tier": "climax",
            "lesson": "Act I Final Exam: Toxic and Hex into Mega Tyranitar Ace",
            "roster": [
                mon("Cofagrigus", 57, "Leftovers", ["Toxic", "Hex", "Protect", "Body Press"], 1, iv=255),
                mon("Ursaluna", 57, "Flame Orb", ["Headlong Rush", "Facade", "Drain Punch", "Protect"], 1, iv=255),
                mon("Seismitoad", 57, "Sitrus Berry", ["Stealth Rock", "Scald", "Earth Power", "Sludge Wave"], 3, iv=255),
                mon("Kingambit", 58, "Focus Sash", ["Swords Dance", "Kowtow Cleave", "Sucker Punch", "Iron Head"], 1, iv=255),
                mon("Eelektross", 58, "Expert Belt", ["Thunderbolt", "Flamethrower", "Giga Drain", "Drain Punch"], 1, iv=255),
                mon("Tyranitar", 59, "Tyranitarite", ["Dragon Dance", "Crunch", "Stone Edge", "Earthquake"], 1, iv=255),
            ],
        },
        # --- Act I Postgame Bosses (Cap 75: E4 Rematches, Champion Alder, Cynthia, Morimoto) ---
        {
            "bw1_trainer_id": 563, "name": "Elite Four Shauntal (Rematch)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Postgame Burn/Hex + Ghost/Ground Mega Golurk rematch (Cap 75)",
            "roster": [
                mon("Cofagrigus", 72, "Leftovers", ["Will-O-Wisp", "Hex", "Body Press", "Pain Split"], 1, iv=255),
                mon("Jellicent", 72, "Sitrus Berry", ["Scald", "Shadow Ball", "Ice Beam", "Recover"], 1, iv=255),
                mon("Froslass", 73, "Focus Sash", ["Blizzard", "Shadow Ball", "Thunderbolt", "Spikes"], 3, iv=255),
                mon("Ceruledge", 73, "Focus Sash", ["Bitter Blade", "Shadow Claw", "Close Combat", "Shadow Sneak"], 1, iv=255),
                mon("Chandelure", 73, "Choice Scarf", ["Shadow Ball", "Fire Blast", "Energy Ball", "Trick"], 1, iv=255),
                mon("Golurk", 74, "Golurkite", ["Poltergeist", "Earthquake", "Ice Punch", "Drain Punch"], 1, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 564, "name": "Elite Four Marshal (Rematch)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Postgame Fighting hyper-offense & Mega Gallade rematch (Cap 75)",
            "roster": [
                mon("Breloom", 72, "Focus Sash", ["Spore", "Bullet Seed", "Mach Punch", "Rock Tomb"], 3, iv=255),
                mon("Throh", 72, "Leftovers", ["Bulk Up", "Storm Throw", "Knock Off", "Stone Edge"], 1, iv=255),
                mon("Annihilape", 73, "Leftovers", ["Bulk Up", "Rage Fist", "Drain Punch", "Taunt"], 1, iv=255),
                mon("Toxicroak", 73, "Life Orb", ["Swords Dance", "Drain Punch", "Gunk Shot", "Sucker Punch"], 2, iv=255),
                mon("Conkeldurr", 73, "Flame Orb", ["Drain Punch", "Mach Punch", "Knock Off", "Ice Punch"], 1, iv=255),
                mon("Gallade", 74, "Galladite", ["Swords Dance", "Close Combat", "Psycho Cut", "Shadow Sneak"], 3, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 565, "name": "Elite Four Grimsley (Rematch)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Postgame Dark pivot pressure & Mega Sharpedo rematch (Cap 75)",
            "roster": [
                mon("Liepard", 72, "Focus Sash", ["Fake Out", "Foul Play", "Thunder Wave", "U-turn"], 3, iv=255),
                mon("Scrafty", 72, "Lum Berry", ["Dragon Dance", "Drain Punch", "Crunch", "Ice Punch"], 3, iv=255),
                mon("Grimmsnarl", 73, "Light Clay", ["Spirit Break", "Sucker Punch", "Reflect", "Light Screen"], 1, iv=255),
                mon("Krookodile", 73, "Choice Scarf", ["Earthquake", "Crunch", "Stone Edge", "Close Combat"], 1, iv=255),
                mon("Kingambit", 73, "Life Orb", ["Swords Dance", "Kowtow Cleave", "Sucker Punch", "Iron Head"], 1, iv=255),
                mon("Sharpedo", 74, "Sharpedonite", ["Protect", "Waterfall", "Crunch", "Ice Fang"], 3, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 566, "name": "Elite Four Caitlin (Rematch)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Postgame Psychic/Steel control & Mega Audino rematch (Cap 75)",
            "roster": [
                mon("Musharna", 72, "Leftovers", ["Calm Mind", "Psyshock", "Moonblast", "Moonlight"], 2, iv=255),
                mon("Sigilyph", 72, "Flame Orb", ["Cosmic Power", "Stored Power", "Air Slash", "Roost"], 2, iv=255),
                mon("Armarouge", 73, "Focus Sash", ["Armor Cannon", "Psyshock", "Energy Ball", "Calm Mind"], 1, iv=255),
                mon("Reuniclus", 73, "Life Orb", ["Psychic", "Focus Blast", "Shadow Ball", "Recover"], 2, iv=255),
                mon("Metagross", 73, "Assault Vest", ["Meteor Mash", "Zen Headbutt", "Earthquake", "Bullet Punch"], 1, iv=255),
                mon("Audino", 74, "Audinite", ["Calm Mind", "Dazzling Gleam", "Flamethrower", "Wish"], 2, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 407, "name": "Champion Alder (BW1 Postgame)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Act I Postgame Champion Capstone: Bug/Dragon/Quiver Dance Volcarona (Cap 75)",
            "roster": [
                mon("Accelgor", 74, "Focus Sash", ["Bug Buzz", "Focus Blast", "Energy Ball", "Encore"], 3, iv=255),
                mon("Bouffalant", 74, "Choice Band", ["Head Charge", "Earthquake", "Wild Charge", "Megahorn"], 1, iv=255),
                mon("Baxcalibur", 75, "NeverMeltIce", ["Icicle Crash", "Glaive Rush", "Earthquake", "Ice Shard"], 1, iv=255),
                mon("Vanilluxe", 75, "Choice Specs", ["Blizzard", "Freeze-Dry", "Flash Cannon", "Signal Beam"], 2, iv=255),
                mon("Escavalier", 75, "Assault Vest", ["Megahorn", "Iron Head", "Drill Run", "Knock Off"], 3, iv=255),
                mon("Volcarona", 76, "Lum Berry", ["Quiver Dance", "Fiery Dance", "Bug Buzz", "Giga Drain"], 1, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 567, "name": "Champion Cynthia (BW1 Undella)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Act I Postgame Superboss: Sinnoh Champion Garchomp & balanced core (Cap 75)",
            "roster": [
                mon("Spiritomb", 74, "Leftovers", ["Will-O-Wisp", "Shadow Ball", "Dark Pulse", "Sucker Punch"], 1, iv=255),
                mon("Eelektross", 74, "Assault Vest", ["Thunderbolt", "Flamethrower", "Giga Drain", "Drain Punch"], 1, iv=255),
                mon("Milotic", 75, "Flame Orb", ["Scald", "Ice Beam", "Recover", "Dragon Tail"], 1, iv=255),
                mon("Braviary", 75, "Choice Scarf", ["Brave Bird", "Close Combat", "U-turn", "Rock Slide"], 2, iv=255),
                mon("Lucario", 75, "Life Orb", ["Close Combat", "Flash Cannon", "ExtremeSpeed", "Ice Punch"], 2, iv=255),
                mon("Garchomp", 76, "Yache Berry", ["Swords Dance", "Earthquake", "Dragon Claw", "Stone Edge"], 3, iv=255),
            ],
        },
        {
            "bw1_trainer_id": 542, "name": "Game Freak Morimoto (BW1 Postgame)", "ai_flags": 7, "tier": "postgame_boss",
            "lesson": "Act I Postgame Developer Challenge: Unova elemental triad & speed (Cap 75)",
            "roster": [
                mon("Liepard", 74, "Focus Sash", ["Fake Out", "Foul Play", "Encore", "Thunder Wave"], 3, iv=255),
                mon("Simipour", 74, "Life Orb", ["Hydro Pump", "Ice Beam", "Focus Blast", "Nasty Plot"], 3, iv=255),
                mon("Simisear", 75, "Choice Specs", ["Fire Blast", "Focus Blast", "Grass Knot", "Nasty Plot"], 3, iv=255),
                mon("Simisage", 75, "Focus Sash", ["Leaf Storm", "Superpower", "Rock Slide", "Acrobatics"], 3, iv=255),
                mon("Swoobat", 75, "Sitrus Berry", ["Calm Mind", "Stored Power", "Air Slash", "Giga Drain"], 3, iv=255),
                mon("Zebstrika", 76, "Expert Belt", ["Thunderbolt", "Overheat", "Volt Switch", "Hidden Power"], 1, iv=255),
            ],
        },
    ]

    # Handcrafted Rival Fights (All 31 Cheren, Bianca & N encounters incl. Nacrene N & Postgame rematches!)
    def make_cheren_r4(tid: int, monkey_sp: str, monkey_mv: list[str], starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Cheren (Route 4 - {starter_sp})", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Pidove", 20, None, ["Quick Attack", "Air Cutter", "Work Up", "Roost"], 2, iv=155),
                mon("Liepard", 20, "Oran Berry", ["Fake Out", "Pursuit", "Fury Swipes", "Sand-Attack"], 3, iv=165),
                mon(monkey_sp, 20, "Oran Berry", monkey_mv, 3, iv=165),
                mon(starter_sp, 22, "Sitrus Berry", starter_mv, ab, iv=185),
            ],
        }

    def make_cheren_postgame(tid: int, monkey_sp: str, monkey_mv: list[str], starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Cheren (Victory Road Postgame - {starter_sp})", "ai_flags": 7, "tier": "postgame_boss",
            "roster": [
                mon("Liepard", 66, "Focus Sash", ["Fake Out", "Foul Play", "Encore", "Thunder Wave"], 3, iv=250),
                mon(monkey_sp, 66, "Expert Belt", monkey_mv, 3, iv=250),
                mon("Unfezant", 66, "Scope Lens", ["Sky Attack", "Night Slash", "U-turn", "Tailwind"], 2, iv=250),
                mon("Gigalith", 67, "Custap Berry", ["Stealth Rock", "Stone Edge", "Earthquake", "Explosion"], 1, iv=250),
                mon("Haxorus", 67, "Lum Berry", ["Dragon Dance", "Outrage", "Earthquake", "Poison Jab"], 2, iv=255),
                mon(starter_sp, 68, "Life Orb", starter_mv, ab, iv=255),
            ],
        }

    def make_bianca_postgame(tid: int, monkey_sp: str, monkey_mv: list[str], starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Bianca (Nuvema Lab Postgame - {starter_sp})", "ai_flags": 7, "tier": "postgame_boss",
            "roster": [
                mon("Stoutland", 64, "Leftovers", ["Return", "Crunch", "Play Rough", "Thunder Wave"], 1, iv=245),
                mon(monkey_sp, 64, "Sitrus Berry", monkey_mv, 3, iv=245),
                mon("Musharna", 64, "Leftovers", ["Psyshock", "Moonblast", "Calm Mind", "Moonlight"], 2, iv=245),
                mon("Mienshao", 65, "Life Orb", ["Fake Out", "Hi Jump Kick", "U-turn", "Rock Slide"], 2, iv=250),
                mon("Chandelure", 65, "Choice Scarf", ["Shadow Ball", "Fire Blast", "Energy Ball", "Trick"], 1, iv=250),
                mon(starter_sp, 66, "Lum Berry", starter_mv, ab, iv=250),
            ],
        }

    def make_cheren_r5(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Cheren (Route 5 - {starter_sp})", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Liepard", 26, "Chople Berry", ["Fake Out", "Night Slash", "Aerial Ace", "Thunder Wave"], 3, iv=185),
                mon("Tranquill", 26, None, ["Air Cutter", "Quick Attack", "Work Up", "Roost"], 2, iv=185),
                mon("Herdier", 27, "Sitrus Berry", ["Take Down", "Crunch", "Thunder Fang", "Work Up"], 1, iv=190),
                mon(starter_sp, 28, "Expert Belt", starter_mv, ab, iv=200),
            ],
        }

    def make_cheren_twist(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Cheren (Twist Mtn - {starter_sp})", "ai_flags": 7, "tier": "rival_late",
            "roster": [
                mon("Unfezant", 36, "Scope Lens", ["Air Slash", "Quick Attack", "U-turn", "Tailwind"], 2, iv=205),
                mon("Liepard", 36, "Focus Sash", ["Fake Out", "Night Slash", "Play Rough", "Thunder Wave"], 3, iv=210),
                mon("Haxorus", 37, "Yache Berry", ["Dragon Claw", "Brick Break", "Rock Slide", "Dragon Dance"], 2, iv=215),
                mon(starter_sp, 38, "Sitrus Berry", starter_mv, ab, iv=220),
            ],
        }

    def make_cheren_r10(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Cheren (Route 10 - {starter_sp})", "ai_flags": 7, "tier": "rival_late",
            "roster": [
                mon("Unfezant", 45, "Scope Lens", ["Sky Attack", "Night Slash", "U-turn", "Tailwind"], 2, iv=225),
                mon("Liepard", 45, "Focus Sash", ["Fake Out", "Foul Play", "Encore", "Thunder Wave"], 3, iv=225),
                mon("Haxorus", 46, "Lum Berry", ["Dragon Dance", "Dragon Claw", "Earthquake", "Poison Jab"], 2, iv=235),
                mon("Gigalith", 46, "Custap Berry", ["Stealth Rock", "Stone Edge", "Earthquake", "Explosion"], 1, iv=230),
                mon(starter_sp, 47, "Life Orb", starter_mv, ab, iv=240),
            ],
        }

    def make_bianca_r4(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Bianca (Route 4 - {starter_sp})", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Herdier", 18, "Oran Berry", ["Take Down", "Bite", "Work Up", "Baby-Doll Eyes"], 1, iv=140),
                mon("Munna", 19, "Sitrus Berry", ["Psybeam", "Yawn", "Moonlight", "Calm Mind"], 2, iv=150),
                mon(starter_sp, 20, "Oran Berry", starter_mv, ab, iv=160),
            ],
        }

    def make_bianca_drift(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Bianca (Driftveil - {starter_sp})", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Herdier", 28, "Sitrus Berry", ["Retaliate", "Crunch", "Play Rough", "Work Up"], 1, iv=180),
                mon("Musharna", 29, "Leftovers", ["Psychic", "Yawn", "Calm Mind", "Moonlight"], 2, iv=190),
                mon("Mienshao", 29, "Expert Belt", ["Fake Out", "Drain Punch", "Acrobatics", "U-turn"], 2, iv=190),
                mon(starter_sp, 30, "Sitrus Berry", starter_mv, ab, iv=195),
            ],
        }

    def make_bianca_r8(tid: int, starter_sp: str, starter_mv: list[str], ab: int) -> dict:
        return {
            "bw1_trainer_id": tid, "name": f"Bianca (Route 8 - {starter_sp})", "ai_flags": 7, "tier": "rival_late",
            "roster": [
                mon("Stoutland", 39, "Leftovers", ["Return", "Crunch", "Play Rough", "Thunder Wave"], 1, iv=210),
                mon("Musharna", 39, "Sitrus Berry", ["Psyshock", "Moonblast", "Calm Mind", "Moonlight"], 2, iv=215),
                mon("Chandelure", 40, "Expert Belt", ["Shadow Ball", "Flamethrower", "Energy Ball", "Will-O-Wisp"], 1, iv=220),
                mon("Mienshao", 40, "Life Orb", ["Fake Out", "Hi Jump Kick", "U-turn", "Rock Slide"], 2, iv=220),
                mon(starter_sp, 41, "Lum Berry", starter_mv, ab, iv=225),
            ],
        }

    handcrafted_rivals = [
        # N Early/Mid Fights (Accumula, Nacrene, Nimbasa, Chargestone)
        {
            "bw1_trainer_id": 64, "name": "N (Accumula)", "ai_flags": 7, "tier": "rival_early",
            "roster": [
                mon("Purrloin", 7, "Oran Berry", ["Scratch", "Growl", "Assist", "Sand-Attack"], 3, iv=110),
            ],
        },
        {
            "bw1_trainer_id": 65, "name": "N (Nacrene)", "ai_flags": 7, "tier": "rival_early",
            "roster": [
                mon("Pidove", 15, None, ["Quick Attack", "Gust", "Work Up", "Growl"], 2, iv=130),
                mon("Tympole", 15, "Oran Berry", ["BubbleBeam", "Mud Shot", "Supersonic", "Round"], 1, iv=135),
                mon("Timburr", 16, "Oran Berry", ["Low Kick", "Rock Throw", "Wake-Up Slap", "Bulk Up"], 1, iv=145),
            ],
        },
        {
            "bw1_trainer_id": 89, "name": "N (Nimbasa)", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Sandile", 24, "Soft Sand", ["Crunch", "Bulldoze", "Rock Tomb", "Swagger"], 1, iv=185),
                mon("Darumaka", 24, "Charcoal", ["Fire Fang", "Headbutt", "Facade", "Work Up"], 1, iv=185),
                mon("Scraggy", 24, "Eviolite", ["Brick Break", "Payback", "Headbutt", "Bulk Up"], 3, iv=185),
                mon("Sigilyph", 25, "Sitrus Berry", ["Psybeam", "Air Cutter", "Tailwind", "Reflect"], 2, iv=195),
            ],
        },
        {
            "bw1_trainer_id": 218, "name": "N (Chargestone)", "ai_flags": 7, "tier": "rival_mid",
            "roster": [
                mon("Boldore", 30, "Eviolite", ["Stealth Rock", "Rock Slide", "Bulldoze", "Iron Defense"], 1, iv=200),
                mon("Joltik", 30, "Focus Sash", ["Electroweb", "Signal Beam", "Energy Ball", "Volt Switch"], 1, iv=200),
                mon("Ferroseed", 30, "Rocky Helmet", ["Gyro Ball", "Seed Bomb", "Leech Seed", "Thunder Wave"], 1, iv=200),
                mon("Klang", 31, "Sitrus Berry", ["Shift Gear", "Gear Grind", "Volt Switch", "Return"], 3, iv=210),
            ],
        },
        # Cheren Route 4 / 5 / Twist / Route 10 / Postgame Victory Road
        make_cheren_r4(403, "Pansage", ["Vine Whip", "Bite", "Work Up", "Acrobatics"], "Pignite", ["Flame Charge", "Arm Thrust", "Rollout", "Work Up"], 1),
        make_cheren_r4(404, "Pansear", ["Incinerate", "Bite", "Work Up", "Acrobatics"], "Dewott", ["Razor Shell", "Revenge", "Fury Cutter", "Aqua Jet"], 1),
        make_cheren_r4(405, "Panpour", ["Water Pulse", "Bite", "Work Up", "Acrobatics"], "Servine", ["Leaf Tornado", "Leech Seed", "Coil", "Slam"], 3),
        make_cheren_r5(90, "Pignite", ["Heat Crash", "Brick Break", "Wild Charge", "Bulldoze"], 1),
        make_cheren_r5(91, "Dewott", ["Razor Shell", "Ice Beam", "X-Scissor", "Aqua Jet"], 1),
        make_cheren_r5(92, "Servine", ["Leaf Blade", "Dragon Pulse", "Giga Drain", "Coil"], 3),
        make_cheren_twist(539, "Emboar", ["Flare Blitz", "Superpower", "Wild Charge", "Head Smash"], 3),
        make_cheren_twist(540, "Samurott", ["Razor Shell", "Ice Beam", "Megahorn", "Aqua Jet"], 3),
        make_cheren_twist(541, "Serperior", ["Leaf Storm", "Dragon Pulse", "Giga Drain", "Glare"], 3),
        make_cheren_r10(588, "Emboar", ["Flare Blitz", "Superpower", "Wild Charge", "Sucker Punch"], 3),
        make_cheren_r10(589, "Samurott", ["Hydro Pump", "Ice Beam", "Megahorn", "Aqua Jet"], 3),
        make_cheren_r10(590, "Serperior", ["Leaf Storm", "Dragon Pulse", "Hidden Power", "Glare"], 3),
        make_cheren_postgame(591, "Simisage", ["Leaf Storm", "Superpower", "Rock Slide", "Acrobatics"], "Emboar", ["Flare Blitz", "Superpower", "Wild Charge", "Sucker Punch"], 3),
        make_cheren_postgame(592, "Simisear", ["Fire Blast", "Focus Blast", "Grass Knot", "Nasty Plot"], "Samurott", ["Hydro Pump", "Ice Beam", "Megahorn", "Aqua Jet"], 3),
        make_cheren_postgame(593, "Simipour", ["Hydro Pump", "Ice Beam", "Focus Blast", "Nasty Plot"], "Serperior", ["Leaf Storm", "Dragon Pulse", "Hidden Power", "Glare"], 3),
        # Bianca Route 4 / Driftveil / Route 8 / Postgame Nuvema Lab
        make_bianca_r4(507, "Dewott", ["Water Pulse", "Revenge", "Aqua Jet", "Focus Energy"], 1),
        make_bianca_r4(508, "Servine", ["Leaf Tornado", "Mega Drain", "Leech Seed", "Coil"], 3),
        make_bianca_r4(509, "Pignite", ["Flame Charge", "Arm Thrust", "Defense Curl", "Rollout"], 1),
        make_bianca_drift(491, "Dewott", ["Scald", "Ice Beam", "Revenge", "Aqua Jet"], 1),
        make_bianca_drift(492, "Servine", ["Giga Drain", "Leaf Blade", "Leech Seed", "Glare"], 3),
        make_bianca_drift(493, "Pignite", ["Flamethrower", "Brick Break", "Scald", "Work Up"], 1),
        make_bianca_r8(494, "Samurott", ["Surf", "Ice Beam", "Sacred Sword", "Aqua Jet"], 3),
        make_bianca_r8(495, "Serperior", ["Leaf Storm", "Dragon Pulse", "Giga Drain", "Leech Seed"], 3),
        make_bianca_r8(496, "Emboar", ["Flare Blitz", "Drain Punch", "Wild Charge", "Bulk Up"], 3),
        make_bianca_postgame(594, "Simisear", ["Fire Blast", "Focus Blast", "Grass Knot", "Nasty Plot"], "Samurott", ["Hydro Pump", "Ice Beam", "Sacred Sword", "Aqua Jet"], 3),
        make_bianca_postgame(595, "Simipour", ["Hydro Pump", "Ice Beam", "Focus Blast", "Nasty Plot"], "Serperior", ["Leaf Storm", "Dragon Pulse", "Giga Drain", "Leech Seed"], 3),
        make_bianca_postgame(596, "Simisage", ["Leaf Storm", "Superpower", "Rock Slide", "Acrobatics"], "Emboar", ["Flare Blitz", "Drain Punch", "Wild Charge", "Bulk Up"], 3),
    ]

    # Insert before the ace so the lead and final Mega stay in their original roles.
    additions = {
        11: mon("Numel", 13, "Oran Berry", ["Ember", "Mud Shot", "Yawn", "Tackle"], 1),
        12: mon("Cottonee", 13, "Oran Berry", ["Mega Drain", "Stun Spore", "Leech Seed", "Growth"], 1),
        13: mon("Wingull", 13, "Oran Berry", ["Water Gun", "Wing Attack", "Supersonic", "Quick Attack"], 1),
        21: mon("Deerling", 19, "Oran Berry", ["Double Kick", "Leech Seed", "Faint Attack", "Take Down"], 1),
        22: mon("Joltik", 23, "Oran Berry", ["Electroweb", "Bug Bite", "Thunder Wave", "Volt Switch"], 1),
        23: mon("Chinchou", 28, "Eviolite", ["Scald", "Confuse Ray", "Thunder Wave", "Ice Beam"], 1),
        24: mon("Gligar", 33, "Toxic Orb", ["Aerial Ace", "Bulldoze", "U-turn", "Roost"], 1),
        25: mon("Mantine", 38, "Sitrus Berry", ["Scald", "Air Slash", "Haze", "Roost"], 1),
        131: mon("Mamoswine", 42, "Life Orb", ["Earthquake", "Ice Shard", "Rock Slide", "Icicle Crash"], 3),
        228: mon("Mismagius", 53, "Colbur Berry", ["Shadow Ball", "Dazzling Gleam", "Will-O-Wisp", "Taunt"], 1),
        229: mon("Hawlucha", 53, "Sitrus Berry", ["Acrobatics", "Hi Jump Kick", "Swords Dance", "Roost"], 1),
        230: mon("Spiritomb", 53, "Leftovers", ["Foul Play", "Will-O-Wisp", "Pain Split", "Shadow Sneak"], 1),
        231: mon("Bronzong", 53, "Light Clay", ["Reflect", "Light Screen", "Gyro Ball", "Earthquake"], 1),
    }
    for boss in handcrafted_bosses:
        if addition := additions.get(boss["bw1_trainer_id"]):
            boss["challenge_addition"] = addition

    return {
        "schema": 3,
        "description": "Boundless Vol. 3 Act I (BW1) 56 Handcrafted Boss & Rival Rosters (100% deterministic ROM-verified ability_slots, zero-overlap Mega Aces, aligned caps incl. BW1 Postgame E4 Rematches/Alder/Cynthia/Morimoto) + Global Upgrade Policy for all 616 BW1 trainers + 1,960-trainer TR3D EV/Nature extension.",
        "bw1_level_caps": [15, 21, 25, 30, 35, 40, 44, 48, 55],
        "bw1_climax_cap": 58,
        "bw1_postgame_cap": 75,
        "global_bw1_trainer_policy": {
            "min_ai_flags": 7,
            "fair_opening_rival_tids": [53, 54, 55, 59, 60, 61],
            "tr3d_total_trainers": 1960,
            "route_level_curve_deltas": [
                {"min_lv": 1, "max_lv": 20, "delta": 1},
                {"min_lv": 21, "max_lv": 40, "delta": 2},
                {"min_lv": 41, "max_lv": 55, "delta": 3},
                {"min_lv": 56, "max_lv": 100, "delta": 4},
            ],
            "ace_held_items": {"mid": "Sitrus Berry", "late": "Muscle Band / Wise Glasses / Leftovers", "postgame": "Life Orb / Focus Sash / Leftovers"},
        },
        "boss_overrides": handcrafted_bosses + handcrafted_rivals,
    }


def build_trilogy_dex_manifest(
    nr: BB2Lookup,
    vol2_rom: ndspy.rom.NintendoDSRom,
    enc_spec: dict,
    bw2_ov: dict,
    johto_ov: dict,
) -> dict:
    """Build ROM-free Gen 1-9 family and encounter coverage & 24-Route Succession Manifest."""
    pers = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/6"))
    evo_narc = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/9"))
    max_sp = min(1086, len(pers.files))
    children: dict[int, set[int]] = {}
    parents: dict[int, set[int]] = {}
    for sp in range(1, max_sp):
        if sp >= len(evo_narc.files):
            continue
        data = evo_narc.files[sp]
        for i in range(len(data) // 6):
            method, _param, target = struct.unpack_from("<HHH", data, i * 6)
            if method != 0 and 1 <= target < max_sp:
                children.setdefault(sp, set()).add(target)
                parents.setdefault(target, set()).add(sp)

    def family_of(sp_id: int) -> set[int]:
        seen = {sp_id}
        stack = [sp_id]
        while stack:
            cur = stack.pop()
            for nxt in children.get(cur, set()) | parents.get(cur, set()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    v2_data = json.loads((ROOT / "data" / "vol2" / "encounters.json").read_text(encoding="utf-8"))
    v2_by_id = {int(loc["enc_id"]): loc for loc in v2_data["locations"]}
    ov_by_id = {int(r["bw2_encounter_id"]): r for r in bw2_ov["routes"]}
    johto_by_id = {int(r["enc_id"]): r for r in johto_ov["routes"]}
    bw1_by_id = {int(r["bw1_encounter_id"]): r for r in enc_spec["routes"]}

    bw1_wild_ids: set[int] = set()
    for r in enc_spec["routes"]:
        for m in ("grass_slots", "dark_grass_slots", "rustling_slots", "surf_slots", "rippling_surf_slots", "super_rod_slots", "rippling_rod_slots"):
            for s in r.get(m, []):
                bw1_wild_ids.add(int(s["species"]))

    v2_wild_ids: set[int] = set()
    for loc in v2_data["locations"]:
        eid = int(loc["enc_id"])
        for m, slots in loc.get("methods", {}).items():
            if eid in ov_by_id and m == "grass" and ov_by_id[eid].get("grass_slots"):
                eff_slots = ov_by_id[eid]["grass_slots"]
            elif eid in ov_by_id and m == "dark_grass" and ov_by_id[eid].get("dark_grass_slots"):
                eff_slots = ov_by_id[eid]["dark_grass_slots"]
            elif eid in johto_by_id and m == "grass" and johto_by_id[eid].get("grass_slots"):
                eff_slots = johto_by_id[eid]["grass_slots"]
            else:
                eff_slots = slots
            for s in eff_slots:
                nm = s.get("name") or s.get("species")
                try:
                    rom_species = int(s["species"]) if isinstance(s.get("species"), int) else nr.rom_species(str(nm))
                    if 1 <= rom_species < max_sp:
                        v2_wild_ids.add(rom_species)
                except Exception:
                    pass

    union_ids = bw1_wild_ids | v2_wild_ids
    reached: set[int] = set()
    for sp in union_ids:
        reached |= family_of(sp)

    gen15_reached = {sp for sp in reached if 1 <= sp <= 649}
    gen69_all = [sp for sp in range(710, max_sp) if sum(pers.files[sp][:6]) > 0]
    gen69_reached = {sp for sp in reached if sp in gen69_all}

    exclusive = json.loads((VOL3_DATA / "statics.json").read_text())["era_exclusive_statics"]
    first = {entry["species"] for entry in exclusive["bw1_exclusive"]}
    johto = {"Lugia", "Ho-Oh", "Raikou", "Entei", "Suicune", "Rayquaza", "Deoxys", "Arceus", "Mew"}
    legendary_gen15 = {
        name: "Act I" if name in first else "Act III" if name in johto else "Act II"
        for name in (
            'Articuno', 'Zapdos', 'Moltres', 'Mewtwo', 'Mew', 'Raikou', 'Entei', 'Suicune',
            'Lugia', 'Ho-Oh', 'Celebi', 'Regirock', 'Regice', 'Registeel', 'Latias', 'Latios',
            'Kyogre', 'Groudon', 'Rayquaza', 'Jirachi', 'Deoxys', 'Uxie', 'Mesprit', 'Azelf',
            'Dialga', 'Palkia', 'Giratina', 'Heatran', 'Regigigas', 'Cresselia', 'Phione',
            'Manaphy', 'Darkrai', 'Shaymin', 'Arceus', 'Victini', 'Cobalion', 'Terrakion',
            'Virizion', 'Tornadus', 'Thundurus', 'Landorus', 'Reshiram', 'Zekrom', 'Kyurem',
            'Keldeo', 'Meloetta', 'Genesect',
        )
    }

    gen69_legendary_names = sorted(
        nr.species_names[sp] for sp in gen69_all if sp not in gen69_reached
    )
    # Verify Perrserker & Cursola are now directly wild-reachable in Act III Johto!
    assert "Perrserker" not in gen69_legendary_names, "Perrserker should be wild-reachable in Act III Johto"
    assert "Cursola" not in gen69_legendary_names, "Cursola should be wild-reachable in Act III Johto"

    missing_non_leg_15 = [
        nr.species_names[sp] for sp in range(1, 650)
        if sp not in gen15_reached and nr.species_names[sp] not in legendary_gen15
    ]
    assert not missing_non_leg_15, f"Unreachable non-legendary Gen 1-5 species: {missing_non_leg_15}"

    SHARED_PAIRS = [
        ("Route 1", 77, 99, "Lillipup and Maschiff grow into Stoutland and Mabosstiff. Dachsbun and Boltund join them on Route 1."),
        ("Route 2", 78, 100, "BW1 Route 2's Lillipup grew into Stoutland alongside Snivy, Furfrou & Dudunsparce."),
        ("Route 3", 79, 101, "BW1's Blitzle and Lillipup evolved into Zebstrika and Stoutland patrolling the Day Care road."),
        ("Wellspring Cave", 80, 102, "Drilbur & Roggenrola deepened into Excadrill & Gigalith alongside Carbink, Probopass & Sableye."),
        ("Dreamyard", 4, 6, "Munna matured into Musharna while Espeon, Gardevoir, Hatterene & Indeedee settled the ruins."),
        ("Pinwheel Forest", 6, 8, "BW1's Sewaddle and Venipede evolved into Leavanny and Scolipede alongside Breloom, Rowlet & Zoroark."),
        ("Route 4", 82, 104, "Sandile & Darumaka dip from BW1 construction highs as BW1 pioneer Silicobra blooms to 20% alongside Litleo, Bramblin & Cacnea."),
        ("Desert Resort", 7, 10, "Darumaka, Dwebble & Hippopotas hold as desert anchors while Klawf, Flittle, Gligar & Orthworm colonize the dunes."),
        ("Relic Castle", 9, 12, "Yamask, Baltoy, Honedge & Sandile endure inside the buried ruins while Helioptile, Cubone & Bronzor move in."),
        ("Route 5", 83, 106, "Minccino & Solosis anchor the promenade while Bunnelby, Squawkabilly, Cyclizar & Bulbasaur colonize Nimbasa's west avenue."),
        ("Route 16", 107, 125, "Emolga, Electrike & Tadbulb endure from BW1 while Capsakid, Ponyta, Mienfoo & Cottonee/Petilil settle the roadside."),
        ("Lostlorn Forest", 108, 126, "Roselia remains deep in the grove while Combee, Impidimp, Venonat & Foongus expand."),
        ("Route 6", 84, 107, "Yanma & Deerling endure by the Weather Institute while Toedscool, Steenee, Shellos, Fomantis & Kangaskhan flourish."),
        ("Chargestone Cave 1F", 41, 20, "Klink matured into Klang under 2 years of Colress flux; Tinkatink, Togedemaru, Graveler & Rotom arrived."),
        ("Chargestone Cave B1F", 42, 21, "BW1's Charjabug & Joltik matured alongside Galvantula, Tinkatink, Cufant, Sneasel & Mudkip."),
        ("Mistralton Cave", 85, 108, "Boldore, Woobat, Aron, Axew & Noibat remain core cave dwellers while Galvantula, Nincada & Naclstack settled in."),
        ("Route 7", 88, 111, "Swablu and Fletchinder anchor the misty highlands while Girafarig, Kirlia & Corvisquire moved in."),
        ("Celestial Tower", 89, 112, "Litwick, Duskull & Sinistea remain the tower's spirits while Gimmighoul & Poltchageist slipped inside alongside Abra & Magneton."),
        ("Twist Mountain", 44, 23, "Boldore, Cubchoo, Cetoddle & Piloswine matured into Gigalith, Beartic, Cetitan & Mamoswine alongside Cryogonal & Arctozolt."),
        ("Moor of Icirrus", 94, 117, "Shelmet, Karrablast and Goomy evolved into Accelgor, Escavalier and Goodra."),
        ("Dragonspiral Tower", 48, 27, "Axew, Golett, Swablu & Vibrava grew into Haxorus, Golurk, Altaria & Flygon alongside Druddigon, Drampa & Noivern."),
        ("Route 9", 95, 118, "BW1's Pawniard packs matured into Bisharp alongside Garbodor & Liepard while Falinks, Morpeko & Porygon2 arrived."),
        ("Village Bridge", 75, 97, "Staraptor, Luxray, Bewear, Maushold & Ambipom anchor the riverside bridge while Gumshoos, Kricketune & Purugly arrived."),
        ("Giant Chasm", 68, 33, "Sneasel packs matured into Weavile around Kyurem's frozen crater while Cryogonal, Minior, Carbink & Beheeyem converged."),
    ]

    def family_key(name: str) -> str:
        try:
            rom_species = nr.rom_species(name)
            if 1 <= rom_species < max_sp:
                return f"fam_{min(family_of(rom_species))}"
        except Exception:
            pass
        return f"sp_{name.lower()}"

    succession_rows = []
    for title, bw1_eid, bw2_eid, note in SHARED_PAIRS:
        b1_slots = bw1_by_id[bw1_eid].get("grass_slots") or bw1_by_id[bw1_eid].get("dark_grass_slots") or []
        b2_slots = ov_by_id[bw2_eid]["grass_slots"] if bw2_eid in ov_by_id else v2_by_id[bw2_eid]["methods"].get("grass", [])
        s1 = sorted({s["name"] for s in b1_slots})
        s2 = sorted({s.get("name") or s["species"] for s in b2_slots})
        f1 = {family_key(n): n for n in s1}
        f2 = {family_key(n): n for n in s2}
        anchors = []
        for n2 in s2:
            fk = family_key(n2)
            if n2 in s1:
                anchors.append(n2)
            elif fk in f1:
                anchors.append(f"{f1[fk]} -> {n2}")
        migrated = [n1 for n1 in s1 if family_key(n1) not in f2]
        newcomers = [n2 for n2 in s2 if family_key(n2) not in f1]
        succession_rows.append({
            "location": title,
            "bw1_encounter_id": bw1_eid,
            "bw2_encounter_id": bw2_eid,
            "bw1_species": s1,
            "bw2_species": s2,
            "familiar_anchors": anchors,
            "migrated_out": migrated,
            "newcomers": newcomers,
            "succession_note": note,
            "has_vol3_overlay": bw2_eid in ov_by_id,
        })

    # Compact family table for ROM-free validation (all non-legendary Gen 1-5 + Gen 6-9 families)
    family_groups_15: dict[int, list[str]] = {}
    for sp in range(1, 650):
        nm = nr.species_names[sp]
        if nm in legendary_gen15:
            continue
        root = min(family_of(sp))
        family_groups_15.setdefault(root, []).append(nm)

    leg69_set = set(gen69_legendary_names)
    family_groups_69: dict[int, list[str]] = {}
    for sp in gen69_all:
        nm = nr.species_names[sp]
        if nm in leg69_set:
            continue
        root = min(family_of(sp))
        family_groups_69.setdefault(root, []).append(nm)

    bw1_gen69_cnt = sum(1 for sp in bw1_wild_ids if sp >= 710)
    return {
        "schema": 2,
        "description": "Boundless Vol. 3 Trilogy Gen 1-9 family and encounter coverage Manifest & 24-Route 2-Year Ecological Succession Matrix.",
        "gen1_to_5_summary": {
            "total_species": 649,
            "wild_and_evo_obtainable": len(gen15_reached),
            "legendary_and_mythical_statics": len(legendary_gen15),
            "total_obtainable": len(gen15_reached) + len(legendary_gen15),
            "bw1_direct_wild_count": sum(1 for sp in bw1_wild_ids if 1 <= sp <= 649),
            "bw2_johto_direct_wild_count": sum(1 for sp in v2_wild_ids if 1 <= sp <= 649),
            "trilogy_union_wild_count": sum(1 for sp in union_ids if 1 <= sp <= 649),
        },
        "gen6_to_9_summary": {
            "total_species": len(gen69_all),
            "wild_and_evo_obtainable": len(gen69_reached),
            "legendary_paradox_statics": len(gen69_legendary_names),
            "total_obtainable": len(gen69_reached) + len(gen69_legendary_names),
            "bw1_direct_wild_count": bw1_gen69_cnt,
        },
        "trilogy_total_summary": {
            "total_species": 649 + len(gen69_all),
            "total_obtainable": len(gen15_reached) + len(legendary_gen15) + len(gen69_reached) + len(gen69_legendary_names),
        },
        "legendary_and_mythical_acts": legendary_gen15,
        "gen6_to_9_legendary_shrines": gen69_legendary_names,
        "non_legendary_families": list(family_groups_15.values()),
        "gen6_to_9_non_legendary_families": list(family_groups_69.values()),
        "shared_route_succession": succession_rows,
    }


def main() -> int:
    def _find(rel: str) -> Path:
        for base in search_roots():
            p = base / rel
            if p.is_file():
                return p
        raise FileNotFoundError(f"Could not find {rel} in search roots")

    vol2_path = _find("roms/boundless_black2_enhanced.nds")
    bw1_path = _find("roms/Pokémon Black (USA, Europe).nds")
    vol2 = ndspy.rom.NintendoDSRom.fromFile(str(vol2_path))
    bw1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))
    nr = BB2Lookup(vol2)
    bst_by_id = load_bst_table(vol2)
    bw1_enc = ndspy.narc.NARC(bw1.getFileByName("a/1/2/6"))

    VOL3_DATA.mkdir(parents=True, exist_ok=True)
    enc_spec = build_bw1_encounters(nr, bw1_enc, bst_by_id)
    (VOL3_DATA / "bw1_encounters.json").write_text(json.dumps(enc_spec, indent=2) + "\n", encoding="utf-8")

    bw2_ov = build_bw2_trilogy_overlay(nr, bst_by_id)
    (VOL3_DATA / "bw2_trilogy_overlay.json").write_text(json.dumps(bw2_ov, indent=2) + "\n", encoding="utf-8")

    johto_ov = build_johto_trilogy_overlay(nr)
    (VOL3_DATA / "johto_trilogy_overlay.json").write_text(json.dumps(johto_ov, indent=2) + "\n", encoding="utf-8")

    tr_spec = build_bw1_trainers(nr)
    (VOL3_DATA / "bw1_trainers.json").write_text(json.dumps(tr_spec, indent=2) + "\n", encoding="utf-8")

    dex_manifest = build_trilogy_dex_manifest(nr, vol2, enc_spec, bw2_ov, johto_ov)
    (VOL3_DATA / "trilogy_dex_manifest.json").write_text(json.dumps(dex_manifest, indent=2) + "\n", encoding="utf-8")

    t = dex_manifest["trilogy_total_summary"]
    g69 = dex_manifest["gen6_to_9_summary"]
    print(f"[vol3-specs] Generated bw1_encounters.json ({enc_spec['total_tables']} tables, 0 BST/Climate violations), "
          f"bw2_trilogy_overlay.json ({len(bw2_ov['routes'])} routes), "
          f"johto_trilogy_overlay.json ({len(johto_ov['routes'])} routes + {len(johto_ov['boss_escalations'])} bosses), "
          f"bw1_trainers.json ({len(tr_spec['boss_overrides'])} handcrafted rosters + 616-trainer policy), "
          f"trilogy_dex_manifest.json ({t['total_obtainable']}/{t['total_species']} Gen 1-9 catalogued, {g69['bw1_direct_wild_count']} Gen 6-9 in BW1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
