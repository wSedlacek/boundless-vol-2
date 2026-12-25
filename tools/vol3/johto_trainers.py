#!/usr/bin/env python3
"""Option A (Fresh-Start Johto, Lv 6-62) trainer compiler & verifier for Boundless Vol. III.

Re-curves Act III Johto Gym Leaders (8), Silver #1/#2 (2), story bosses, and Act III Johto route/gym
trainers to the Option A Fresh-Start Johto level caps [24, 29, 34, 39, 44, 49, 54, 59]
using Base BB2's ROM-verified Olivine-arrival progression order:
  Chuck (24) -> Jasmine (29) -> Morty (34) -> Falkner (39) ->
  Bugsy (44) -> Whitney (49) -> Pryce (54) -> Clair (59)

Explicitly leaves:
  - Excluded Base BB2 trainers (39 Team Flare incl. Lysandre #1/#2, Bell Tower Hilda/Hilbert) untouched.
  - Postgame Pinnacle trainers (Route 26-27, Silver #3, Indigo Plateau E4 + Lance,
    Sinjoh/Undella Cynthia, Ho-Oh Kimono Girls, AZ, Alder, Mt. Silver Red) untouched.
  - All Unova trainers untouched.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402

from tools.vol2.vol2_lib import (  # noqa: E402
    BB2Lookup,
    decode_evo_target,
    encode_trainer,
    personal_index_for,
    parse_levelup_learnset,
    read_personal,
)
from tools.vol3.trainer_profiles import (  # noqa: E402
    Stats,
    build_tr3d_trainer_block,
    bw1_route_ace_item,
    personal_stats,
)
from tools.workspace import search_roots  # noqa: E402

DEFAULT_SPEC_PATH = ROOT / "data" / "vol3" / "johto_option_a_trainers.json"

# Gen 5 / BB2 a/0/1/9 evolution method thresholds for de-evolving over-leveled route mons.
LEVEL_EVO_METHODS = frozenset({4, 9, 10, 11, 12, 13, 14, 15, 23, 24, 32, 33, 35, 43, 45})
BABY_EVO_METHODS = frozenset({1, 3, 19})
FRIENDSHIP_OR_MOVE_EVO_METHODS = frozenset({21, 22, 36, 37, 38, 39, 42})
STONE_OR_TRADE_EVO_METHODS = frozenset({5, 6, 7, 8, 17, 18, 20, 41, 44})

ORAN_BERRY_ID = 155
SITRUS_BERRY_ID = 158
MEGA_STONE_MIN_ID = 640

# a/0/9/2[1272..1328] store legacy Vol. II Boss Nature/IV/EV/Shiny override blobs and 1329 is TR3D.
# Native TrainerUtil_LoadParty only reads Challenge Mode alternate parties from 871..999.
LEGACY_BOSS_OVERRIDE_MIN_ID = 1272
LEGACY_BOSS_OVERRIDE_MAX_ID = 1329
CHALLENGE_PARTY_MIN_ID = 871
CHALLENGE_PARTY_MAX_ID = 999

# High-power competitive held items stripped on early/mid Option A route trainers.
LATE_COMPETITIVE_ITEMS = frozenset({
    220,  # Choice Band
    234,  # Leftovers
    270,  # Life Orb
    275,  # Focus Sash
    287,  # Choice Scarf
    297,  # Choice Specs
    538,  # Eviolite
    540,  # Rocky Helmet
    541,  # Air Balloon
    640,  # Assault Vest / Mega stone boundary
})


def load_johto_option_a_spec(path: Path | None = None) -> dict:
    spec_path = path or DEFAULT_SPEC_PATH
    return json.loads(spec_path.read_text(encoding="utf-8"))


def excluded_trainer_ids(spec: dict) -> set[int]:
    ex = spec.get("excluded_trainers", {})
    out: set[int] = set()
    for group in ex.values():
        out.update(int(tid) for tid in group)
    return out


def postgame_untouched_ids(spec: dict) -> set[int]:
    pg = spec.get("postgame_pinnacle_untouched", {})
    out: set[int] = set()
    for group in pg.values():
        out.update(int(tid) for tid in group)
    return out


def min_evolution_level(method: int, param: int) -> int | None:
    """Return the minimum legal/appropriate level for an a/0/1/9 evolution entry."""
    if method == 0:
        return None
    if method in LEVEL_EVO_METHODS:
        return max(2, int(param))
    if method == 34:  # Level with Dark-type in party (Pancham -> Pangoro: low byte is level)
        lv = int(param & 0xFF)
        return max(2, lv if lv > 0 else 32)
    if method in BABY_EVO_METHODS:
        return 12
    if method in FRIENDSHIP_OR_MOVE_EVO_METHODS:
        return 25
    if method in STONE_OR_TRADE_EVO_METHODS:
        return 28
    return 28


def _personal_index_to_species_form(n016_files: list[bytes]) -> dict[int, tuple[int, int]]:
    """Map every personal NARC entry index back to (base_species_id, form_id)."""
    mapping: dict[int, tuple[int, int]] = {}
    claimed_forms: set[int] = set()
    for sid, raw in enumerate(n016_files):
        if sid in claimed_forms or len(raw) < 33:
            continue
        mapping[sid] = (sid, 0)
        form_base = struct.unpack_from("<H", raw, 28)[0]
        form_cnt = raw[32]
        # Skip Base BB2's dummy container slot (sid=709, form_cnt=231) whose form table spans Gen 9/Hisui species IDs.
        if sid == 709 or form_cnt > 35:
            continue
        if form_base > sid and form_cnt > 1:
            for fm in range(1, form_cnt):
                idx = form_base + fm - 1
                if idx < len(n016_files):
                    mapping[idx] = (sid, fm)
                    claimed_forms.add(idx)
    return mapping


def build_reverse_evolution_map(
    n016_files: list[bytes],
    n019_files: list[bytes],
) -> dict[tuple[int, int], tuple[int, int, int]]:
    """Build (dst_species, dst_form) -> (src_species, src_form, min_level) from a/0/1/9."""
    idx_to_sf = _personal_index_to_species_form(n016_files)

    class _N016Shim:
        def __init__(self, files: list[bytes]) -> None:
            self.files = files

    n016_shim = _N016Shim(n016_files)
    pre_evo: dict[tuple[int, int], tuple[int, int, int]] = {}

    for src_idx, raw in enumerate(n019_files):
        if src_idx == 0 or len(raw) < 6:
            continue
        src_sp, src_form = idx_to_sf.get(src_idx, (src_idx, 0))
        for slot in range(len(raw) // 6):
            method, param, target_word = struct.unpack_from("<HHH", raw, slot * 6)
            if method == 0 or target_word == 0:
                continue
            threshold = min_evolution_level(method, param)
            if threshold is None:
                continue
            dst_sp, dst_form = decode_evo_target(target_word, src_form, n016_shim)
            if dst_sp == 0 or (dst_sp, dst_form) == (src_sp, src_form):
                continue
            prev = pre_evo.get((dst_sp, dst_form))
            if prev is None or threshold < prev[2]:
                pre_evo[(dst_sp, dst_form)] = (src_sp, src_form, threshold)

    return pre_evo


# Deterministic type-matched non-starter, non-pseudo base-stage pool (BST <= 360) for early-route
# high-BST / Paradox / Legendary single-stage species that cannot de-evolve below Lv 25.
EARLY_BASE_POOL_BY_TYPE: dict[int, tuple[int, ...]] = {
    0: (506, 504, 725, 16),   # Normal: Lillipup, Patrat, Skwovet, Pidgey
    1: (532, 296, 56, 66),    # Fighting: Timburr, Makuhita, Mankey, Machop
    2: (519, 755, 396, 16),   # Flying: Pidove, Rookidee, Starly, Pidgey
    3: (543, 23, 88, 109),    # Poison: Venipede, Ekans, Grimer, Koffing
    4: (529, 194, 104, 551),  # Ground: Drilbur, Wooper, Cubone, Sandile
    5: (524, 74, 798, 723),   # Rock: Roggenrola, Geodude, Nacli, Rockruff
    6: (540, 595, 739, 543),  # Bug: Sewaddle, Joltik, Dewpider, Venipede
    7: (607, 355, 92, 353),   # Ghost: Litwick, Duskull, Gastly, Shuppet
    8: (304, 81, 436, 599),   # Steel: Aron, Magnemite, Bronzor, Klink
    9: (58, 228, 37, 322),    # Fire: Growlithe, Houndour, Vulpix, Numel
    10: (60, 535, 116, 341),  # Water: Poliwag, Tympole, Horsea, Corphish
    11: (548, 285, 546, 273), # Grass: Petilil, Shroomish, Cottonee, Seedot
    12: (730, 522, 179, 773), # Electric: Pawmi, Blitzle, Mareep, Yamper
    13: (517, 63, 867, 280),  # Psychic: Munna, Abra, Espurr, Ralts
    14: (363, 220, 361, 582), # Ice: Spheal, Swinub, Snorunt, Vanillite
    15: (843, 610, 882, 333), # Dragon: Noibat, Axew, Applin, Swablu
    16: (509, 261, 570, 551), # Dark: Purrloin, Poochyena, Zorua, Sandile
    17: (764, 175, 280, 546), # Fairy: Fidough, Togepi, Ralts, Cottonee
}

# Type-matched non-legendary evolved pool for replacing Legendaries/Paradoxes on mid/late route trainers (Lv >= 40).
LATE_NON_LEGENDARY_POOL_BY_TYPE: dict[int, tuple[int, ...]] = {
    0: (508, 143, 398, 18),   # Normal: Stoutland, Snorlax, Staraptor, Pidgeot
    1: (534, 297, 68, 448),   # Fighting: Conkeldurr, Hariyama, Machamp, Lucario
    2: (398, 469, 430, 169),  # Flying: Staraptor, Yanmega, Honchkrow, Crobat
    3: (545, 169, 454, 110),  # Poison: Scolipede, Crobat, Toxicroak, Weezing
    4: (530, 330, 553, 472),  # Ground: Excadrill, Flygon, Krookodile, Gliscor
    5: (526, 208, 464, 227),  # Rock: Gigalith, Steelix, Rhyperior, Skarmory
    6: (545, 596, 212, 214),  # Bug: Scolipede, Galvantula, Scizor, Heracross
    7: (609, 429, 94, 477),   # Ghost: Chandelure, Mismagius, Gengar, Dusknoir
    8: (462, 212, 208, 306),  # Steel: Magnezone, Scizor, Steelix, Aggron
    9: (59, 229, 609, 323),   # Fire: Arcanine, Houndoom, Chandelure, Camerupt
    10: (130, 230, 342, 537), # Water: Gyarados, Kingdra, Crawdaunt, Seismitoad
    11: (549, 286, 407, 465), # Grass: Lilligant, Breloom, Roserade, Tangrowth
    12: (604, 462, 181, 466), # Electric: Eelektross, Magnezone, Ampharos, Electivire
    13: (65, 282, 475, 579),  # Psychic: Alakazam, Gardevoir, Gallade, Reuniclus
    14: (473, 461, 478, 365), # Ice: Mamoswine, Weavile, Froslass, Walrein
    15: (330, 612, 230, 844), # Dragon: Flygon, Haxorus, Kingdra, Noivern
    16: (553, 461, 229, 430), # Dark: Krookodile, Weavile, Houndoom, Honchkrow
    17: (282, 468, 184, 36),  # Fairy: Gardevoir, Togekiss, Azumarill, Clefable
}

# Fallback Legendary/Mythical/Paradox IDs always banned from regular Act III route/gym trainers even in ROM-free tests.
DEFAULT_BANNED_ROUTE_SPECIES_IDS: frozenset[int] = frozenset({
    144, 145, 146, 150, 151,
    243, 244, 245, 249, 250, 251,
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386,
    480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493,
    494, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649,
    1069,  # Kubfu
})

_PARADOX_NAMES = frozenset({
    "Great Tusk", "ScreamTail", "BruteBonnt", "FluttrMane", "SlithrWing", "SandyShcks",
    "RoarngMoon", "WalkingWak", "GougingFir", "RagingBolt",
    "IronTreads", "IronBundle", "Iron Hands", "IronJuglis", "Iron Moth", "IronThorns",
    "IronValint", "IronLeaves", "IronBouldr", "Iron Crown",
})


def build_banned_route_species_ids(lookup: BB2Lookup) -> frozenset[int]:
    """Return every Legendary, Mythical, Ultra Beast, and Paradox species ID in the ROM."""
    manifest_path = ROOT / "data" / "vol3" / "trilogy_dex_manifest.json"
    banned_names = set(_PARADOX_NAMES)
    if manifest_path.is_file():
        dm = json.loads(manifest_path.read_text(encoding="utf-8"))
        for key in ("legendary_and_mythical_acts", "gen6_to_9_legendary_shrines"):
            val = dm.get(key, {})
            if isinstance(val, dict):
                banned_names.update(val.keys())
            elif isinstance(val, list):
                banned_names.update(str(x) for x in val)
    out = set(DEFAULT_BANNED_ROUTE_SPECIES_IDS)
    for idx, nm in enumerate(lookup.species_names):
        if nm in banned_names:
            out.add(idx)
    return frozenset(out)


def deevolve_species_for_level(
    species_id: int,
    form: int,
    level: int,
    pre_evo: dict[tuple[int, int], tuple[int, int, int]],
) -> tuple[int, int]:
    """De-evolve (species_id, form) until its evolution threshold is <= level."""
    sp, fm = species_id, form
    visited = {(sp, fm)}
    for _ in range(4):
        parent = pre_evo.get((sp, fm))
        if parent is None and fm != 0:
            parent = pre_evo.get((sp, 0))
        if parent is None:
            break
        src_sp, src_form, threshold = parent
        if level >= threshold:
            break
        if (src_sp, src_form) in visited:
            break
        visited.add((src_sp, src_form))
        sp, fm = src_sp, src_form
    return sp, fm


def _downtier_high_bst_early_species(
    sp: int,
    fm: int,
    level: int,
    n016: ndspy.narc.NARC,
    sp_stats: dict[int, Stats],
    seed: int,
    banned_species: frozenset[int] = DEFAULT_BANNED_ROUTE_SPECIES_IDS,
) -> tuple[int, int]:
    """Ban Legendaries/Mythicals/Paradoxes at any Act III route level, and downtier early high-BST mons."""
    force_swap = sp in banned_species
    if not force_swap and (level > 25 or len(n016.files) < 1000):
        return sp, fm
    bst_cap = 380 if level <= 15 else 440
    try:
        p_idx = personal_index_for(n016, sp, fm)
    except (IndexError, ValueError):
        p_idx = sp
    stats = sp_stats.get(p_idx) or sp_stats.get(sp)
    if not force_swap and (not stats or sum(stats) < bst_cap):
        return sp, fm
    pdata = read_personal(bytes(n016.files[p_idx])) if p_idx < len(n016.files) else None
    type_id = int(pdata["type1"]) if pdata else 0
    pool_map = LATE_NON_LEGENDARY_POOL_BY_TYPE if level >= 40 else EARLY_BASE_POOL_BY_TYPE
    pool = pool_map.get(type_id, pool_map[0])
    chosen = pool[seed % len(pool)]
    if chosen < len(n016.files):
        return chosen, 0
    return sp, fm


def rescale_party_levels(
    orig_levels: list[int],
    min_lv: int,
    max_lv: int,
    *,
    split_cap: int | None = None,
) -> list[int]:
    """Smoothly rescale a trainer's party levels into [min_lv, max_lv] (< split_cap)."""
    if not orig_levels:
        return []
    cap_hi = min(max_lv, split_cap - 1) if split_cap is not None else max_lv
    cap_lo = min(min_lv, cap_hi)
    if len(orig_levels) == 1:
        return [max(1, min(100, cap_hi))]
    lo, hi = min(orig_levels), max(orig_levels)
    out: list[int] = []
    last_idx = len(orig_levels) - 1
    for idx, lv in enumerate(orig_levels):
        if hi == lo:
            scaled = cap_hi if idx == last_idx else cap_lo
        else:
            frac = (lv - lo) / (hi - lo)
            scaled = int(round(cap_lo + frac * (cap_hi - cap_lo)))
        out.append(max(cap_lo, min(cap_hi, scaled)))
    return out


def select_level_legal_moves(
    learnset_raw: bytes,
    level: int,
    moves_files: list[bytes],
) -> list[int]:
    """Pick up to 4 level-legal moves from a/0/1/8 at <= level (ensuring damaging coverage)."""
    pairs = parse_levelup_learnset(learnset_raw)
    ordered_legal: list[int] = []
    seen: set[int] = set()
    for learn_lv, mid in pairs:
        if learn_lv <= level and mid > 0:
            if mid in seen:
                ordered_legal.remove(mid)
            seen.add(mid)
            ordered_legal.append(mid)

    if not ordered_legal:
        # Fallback: take earliest moves from learnset even if learnset starts above level.
        for _, mid in pairs:
            if mid > 0 and mid not in seen:
                seen.add(mid)
                ordered_legal.append(mid)
            if len(ordered_legal) >= 4:
                break

    if not ordered_legal:
        return [33, 0, 0, 0]  # Tackle fallback

    def is_damaging(mid: int) -> bool:
        if mid <= 0 or mid >= len(moves_files):
            return False
        raw = moves_files[mid]
        return len(raw) >= 4 and raw[2] in (1, 2) and raw[3] > 0

    chosen = ordered_legal[-4:]
    dmg_count = sum(1 for m in chosen if is_damaging(m))
    if dmg_count < 2:
        earlier_dmg = [m for m in ordered_legal[:-4] if is_damaging(m)]
        for extra in reversed(earlier_dmg):
            if dmg_count >= 2:
                break
            for idx, cur in enumerate(chosen):
                if not is_damaging(cur):
                    chosen[idx] = extra
                    dmg_count += 1
                    break

    while len(chosen) < 4:
        chosen.append(0)
    return chosen[:4]


def sanitize_route_item(
    item_id: int,
    new_lv: int,
    is_ace: bool,
    sp_stats: dict[int, Stats],
    sp: int,
) -> int:
    """Scale down overpowered held items on Act III Johto route/gym trainers."""
    was_mega = item_id >= MEGA_STONE_MIN_ID
    if was_mega:
        item_id = 0
    if new_lv < 20:
        return ORAN_BERRY_ID if (is_ace and (item_id > 0 or was_mega)) else 0
    if new_lv < 36:
        if was_mega or item_id in LATE_COMPETITIVE_ITEMS:
            return SITRUS_BERRY_ID if is_ace else 0
        return SITRUS_BERRY_ID if (is_ace and item_id > 0) else 0
    if new_lv < 48:
        if was_mega or item_id in LATE_COMPETITIVE_ITEMS:
            return bw1_route_ace_item(new_lv, sp, sp_stats) if is_ace else 0
        return item_id if is_ace else 0
    if item_id == 0 and is_ace:
        return bw1_route_ace_item(new_lv, sp, sp_stats)
    return item_id


def _clamp_ability_byte(
    ab_byte: int,
    sp: int,
    form: int,
    n016: ndspy.narc.NARC,
) -> int:
    slot = (ab_byte >> 4) & 0xF
    gender = ab_byte & 0xF
    if slot == 0:
        return ab_byte
    try:
        p_idx = personal_index_for(n016, sp, form)
        pdata = read_personal(bytes(n016.files[p_idx]))
        if slot == 2 and pdata["ability2"] == 0:
            slot = 1
        elif slot == 3 and pdata["ability_hidden"] == 0:
            slot = 1
    except (IndexError, ValueError):
        slot = 1
    return ((slot & 0xF) << 4) | gender


def scale_route_trainer_binary(
    trdata: bytes,
    trpoke: bytes,
    target_min: int,
    target_max: int,
    *,
    split_cap: int,
    pre_evo: dict[tuple[int, int], tuple[int, int, int]],
    n016: ndspy.narc.NARC,
    n018_files: list[bytes],
    moves_files: list[bytes],
    sp_stats: dict[int, Stats],
    tid_seed: int = 0,
    banned_species: frozenset[int] = DEFAULT_BANNED_ROUTE_SPECIES_IDS,
) -> tuple[bytes, bytes, list[tuple[int, int]], list[set[int]], int]:
    """Scale levels, de-evolve over-leveled species, and rebuild level-legal moves."""
    if len(trdata) < 4:
        return trdata, trpoke, [], [], 0
    out_d = bytearray(trdata)
    fmt = out_d[0]
    count = out_d[3]
    stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt)
    if stride is None or count == 0 or len(trpoke) < count * stride:
        return bytes(out_d), trpoke, [], [], 0

    # Cap party sizes on early Act III Prologue routes (Lv <= 15) so starting at Lv 5 feels authentic.
    if split_cap <= 18 and target_max <= 15:
        max_party = 2 if target_max <= 10 else 3
        if out_d[2] == 1:  # Double battle requires >= 2 mons
            max_party = max(2, max_party)
        if count > max_party:
            count = max_party
            out_d[3] = count

    orig_levels = [
        struct.unpack_from("<H", trpoke, i * stride + 2)[0]
        for i in range(count)
    ]
    new_levels = rescale_party_levels(orig_levels, target_min, target_max, split_cap=split_cap)

    # Always emit explicit level-legal moves (fmt |= 1) so no Lv 70 moves survive down-scaling.
    new_fmt = fmt | 0x01
    out_d[0] = new_fmt
    if len(out_d) >= 16:
        cur_ai = struct.unpack_from("<I", out_d, 12)[0]
        struct.pack_into("<I", out_d, 12, cur_ai | 0x07)

    out_p = bytearray()
    final_mons: list[tuple[int, int]] = []
    categories: list[set[int]] = []
    deevolved_count = 0

    for i in range(count):
        off = i * stride
        iv_byte, ab_byte, _old_lv, sp_raw, fm_raw = struct.unpack_from("<BBHHH", trpoke, off)
        orig_sp = sp_raw & 0x7FF
        orig_fm = fm_raw
        new_lv = new_levels[i]
        is_ace = i == count - 1

        sp, fm = deevolve_species_for_level(orig_sp, orig_fm, new_lv, pre_evo)
        sp, fm = _downtier_high_bst_early_species(
            sp, fm, new_lv, n016, sp_stats, tid_seed + i, banned_species=banned_species
        )
        if (sp, fm) != (orig_sp, orig_fm):
            deevolved_count += 1
            ab_byte = _clamp_ability_byte(ab_byte, sp, fm, n016)

        iv_new = min(200, max(60, 60 + new_lv * 2))
        out_p.extend(struct.pack("<BBHHH", iv_new, ab_byte, new_lv, sp, fm))

        if new_fmt & 2:
            old_item = struct.unpack_from("<H", trpoke, off + 8)[0] if (fmt & 2) else 0
            new_item = sanitize_route_item(old_item, new_lv, is_ace, sp_stats, sp)
            out_p.extend(struct.pack("<H", new_item))

        try:
            p_idx = personal_index_for(n016, sp, fm)
        except (IndexError, ValueError):
            p_idx = sp
        ls_raw = n018_files[p_idx] if p_idx < len(n018_files) else (n018_files[sp] if sp < len(n018_files) else b"")
        legal_moves = select_level_legal_moves(ls_raw, new_lv, moves_files)
        out_p.extend(struct.pack("<4H", *legal_moves))

        cats = {
            moves_files[m][2]
            for m in legal_moves
            if 0 < m < len(moves_files) and len(moves_files[m]) >= 3
        }
        categories.append(cats)
        final_mons.append((sp, new_lv))

    return bytes(out_d), bytes(out_p), final_mons, categories, deevolved_count


def _resolve_curated_party_for_rom(
    party: list[dict],
    lookup: BB2Lookup,
    n016: ndspy.narc.NARC,
) -> list[dict]:
    """Resolve curated ability names cleanly on both Vol. II and unpatched Base BB2 ROMs."""
    resolved: list[dict] = []
    for mon in party:
        m = dict(mon)
        if "ability" in m:
            sp_id = lookup.rom_species(m["species"])
            fm = int(m.get("form", 0))
            p_idx = personal_index_for(n016, sp_id, fm)
            pdata = read_personal(bytes(n016.files[p_idx]))
            try:
                want_ab = lookup.ability_id(m["ability"])
            except KeyError:
                want_ab = -1
            if want_ab not in (pdata["ability1"], pdata["ability2"], pdata["ability_hidden"]):
                # Base BB2 ROM does not have Vol. II's ability reassignments; keep deterministic ability_slot.
                m.pop("ability", None)
                m["ability_slot"] = int(mon.get("ability_slot", 1))
        resolved.append(m)
    return resolved


def _encode_curated_trainer(
    orig_hdr: bytes,
    spec_entry: dict,
    party: list[dict],
    lookup: BB2Lookup,
    n016: ndspy.narc.NARC,
    moves_files: list[bytes],
) -> tuple[bytes, bytes, list[tuple[int, int]], list[set[int]]]:
    resolved_party = _resolve_curated_party_for_rom(party, lookup, n016)
    enc_spec = {
        "id": spec_entry["id"],
        "battle_format": spec_entry.get("battle_format", "Single"),
        "default_ivs": spec_entry.get("default_ivs", 220),
        "money": orig_hdr[17] if len(orig_hdr) > 17 else 0,
        "format_flag": 3,
        "pokemon": resolved_party,
    }
    hdr_new, party_blob = encode_trainer(orig_hdr, enc_spec, lookup, n016)
    header = bytearray(orig_hdr)
    if len(header) < 20:
        header.extend(b"\x00" * (20 - len(header)))
    header[0] = hdr_new[0]
    header[2] = hdr_new[2]
    header[3] = hdr_new[3]
    # Support explicit extended trainer class override (e.g. cls=274 Team Rocket Boss Giovanni)
    if "trainer_class" in spec_entry:
        cls_val = int(spec_entry["trainer_class"])
        header[1] = cls_val & 0xFF
        if cls_val >= 256:
            header[16] |= 0x02
        else:
            header[16] &= ~0x02
    # Enforce explicit AI flags if provided (clearing legacy tag-battle bits), else keep smart AI.
    if "ai_flags" in spec_entry:
        struct.pack_into("<I", header, 12, int(spec_entry["ai_flags"]))
    else:
        cur_ai = struct.unpack_from("<I", header, 12)[0]
        struct.pack_into("<I", header, 12, cur_ai | 0x07)

    mons = [(lookup.rom_species(m["species"]), int(m["level"])) for m in resolved_party]
    cats = [
        {
            moves_files[mid][2]
            for mv in m.get("moves", [])
            for mid in (lookup.move_id(mv),)
            if 0 < mid < len(moves_files) and len(moves_files[mid]) >= 3
        }
        for m in resolved_party
    ]
    return bytes(header), party_blob, mons, cats


def apply_johto_option_a_trainers(
    vol2_rom: ndspy.rom.NintendoDSRom,
    trd_files: list[bytes],
    trp_files: list[bytes],
    *,
    spec_path: Path | None = None,
) -> dict:
    """Apply Option A Fresh-Start Johto trainers in place to trd_files and trp_files.

    Updates:
      - All 8 Johto Gym Leaders (Normal + Challenge alternate party when TR3D is present)
      - Silver #1 (Sprout Tower) and Silver #2 (Ecruteak Dance Theater)
      - All 196 Act III Johto route/dungeon/gym trainers (levels, de-evolution, level-legal moves)
      - TR3D footer blocks (Easy/Normal/Challenge IVs/EVs/Natures) whenever trp_files[-1] is TR3D.

    Returns a detailed summary dict with counts and zero-violation audit telemetry.
    """
    spec = load_johto_option_a_spec(spec_path)
    excluded = excluded_trainer_ids(spec)
    postgame = postgame_untouched_ids(spec)

    lookup = BB2Lookup(vol2_rom)
    n016 = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/6"))
    n018 = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/8"))
    n019 = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/1/9"))
    n021 = ndspy.narc.NARC(vol2_rom.getFileByName("a/0/2/1"))

    sp_stats = personal_stats(n016.files)
    pre_evo = build_reverse_evolution_map(n016.files, n019.files)
    banned_route_species = build_banned_route_species_ids(lookup)

    has_tr3d = len(trp_files) > 0 and bytes(trp_files[-1]).startswith(b"TR3D")
    tr3d_buf = bytearray(trp_files[-1]) if has_tr3d else None
    tr3d_count = struct.unpack_from("<H", tr3d_buf, 6)[0] if tr3d_buf is not None else 0

    def tr3d_challenge_source(tid: int) -> int:
        if tr3d_buf is None or tid >= tr3d_count:
            return 0
        off = 16 + tid * 288
        if off + 288 > len(tr3d_buf):
            return 0
        return struct.unpack_from("<H", tr3d_buf, off + 206)[0]

    def validate_writable_tid(tid: int, *, is_challenge: bool = False) -> None:
        if LEGACY_BOSS_OVERRIDE_MIN_ID <= tid <= LEGACY_BOSS_OVERRIDE_MAX_ID:
            raise ValueError(
                f"Trainer/party ID {tid} collides with reserved legacy boss override / TR3D bank "
                f"({LEGACY_BOSS_OVERRIDE_MIN_ID}..{LEGACY_BOSS_OVERRIDE_MAX_ID})"
            )
        if is_challenge and not (CHALLENGE_PARTY_MIN_ID <= tid <= CHALLENGE_PARTY_MAX_ID):
            raise ValueError(
                f"Challenge party ID {tid} outside native TrainerUtil_LoadParty range "
                f"({CHALLENGE_PARTY_MIN_ID}..{CHALLENGE_PARTY_MAX_ID})"
            )

    def ensure_trainer_slot(tid: int) -> None:
        nonlocal tr3d_count
        validate_writable_tid(tid)
        if tid < len(trd_files):
            return
        pad_d = bytes(20)
        pad_p = trp_files[0] if trp_files else b""
        while len(trd_files) <= tid:
            trd_files.append(pad_d)
        body_len = len(trp_files) - (1 if has_tr3d else 0)
        if body_len <= tid:
            insert_at = body_len
            need = tid + 1 - body_len
            if has_tr3d:
                trp_files[insert_at:insert_at] = [pad_p] * need
            else:
                trp_files.extend([pad_p] * need)
        if tr3d_buf is not None and tid >= tr3d_count:
            extra = tid + 1 - tr3d_count
            tr3d_buf.extend(bytes(extra * 288))
            tr3d_count = tid + 1
            struct.pack_into("<H", tr3d_buf, 6, tr3d_count)

    def write_tr3d(tid: int, block: bytes) -> None:
        if tr3d_buf is None or tid >= tr3d_count:
            return
        off = 16 + tid * 288
        if off + 288 <= len(tr3d_buf):
            tr3d_buf[off : off + 288] = block

    gym_summaries: list[dict] = []
    rival_summaries: list[dict] = []
    story_boss_summaries: list[dict] = []
    trainer_name_overrides: dict[int, str] = {}
    route_count = 0
    challenge_updated = 0
    deevolved_total = 0
    out_of_band: list[str] = []
    touched_ids: set[int] = set()

    # 1. Curated 8 Johto Gym Leaders (Normal + Challenge)
    for gym in spec["gym_leaders"]:
        tid = int(gym["id"])
        if tid in excluded or tid in postgame:
            raise ValueError(f"Gym Leader {tid} overlaps excluded/postgame set")
        touched_ids.add(tid)

        hdr, party_blob, mons, cats = _encode_curated_trainer(
            trd_files[tid], gym, gym["pokemon"], lookup, n016, n021.files
        )
        trd_files[tid] = hdr
        trp_files[tid] = party_blob

        lvs = [lv for _, lv in mons]
        cap = int(gym["cap"])
        if max(lvs) > cap + 1 or max(lvs) < cap:
            out_of_band.append(f"Gym {gym['name']} ({tid}) ace Lv {max(lvs)} outside [{cap}, {cap + 1}]")
        for (sp, lv), mon in zip(mons, gym["pokemon"]):
            fm = int(mon.get("form", 0))
            if deevolve_species_for_level(sp, fm, lv, pre_evo) != (sp, fm):
                out_of_band.append(f"Gym {gym['name']} ({tid}) species {sp} (form {fm}) over-evolved for Lv {lv}")

        if tr3d_buf is not None:
            blk = bytearray(
                build_tr3d_trainer_block(sp_stats, mons, is_boss=True, is_johto_boss=False, categories=cats)
            )
            ch_src = tr3d_challenge_source(tid) or int(gym.get("challenge_party_id", 0))
            if ch_src and ch_src < len(trd_files) and gym.get("challenge_pokemon"):
                validate_writable_tid(ch_src, is_challenge=True)
                ch_hdr, ch_party, ch_mons, ch_cats = _encode_curated_trainer(
                    trd_files[tid], gym, gym["challenge_pokemon"], lookup, n016, n021.files
                )
                trd_files[ch_src] = ch_hdr
                trp_files[ch_src] = ch_party
                alt_blk = build_tr3d_trainer_block(
                    sp_stats, ch_mons, is_boss=True, is_johto_boss=False, categories=ch_cats
                )
                write_tr3d(ch_src, alt_blk)
                blk[192:] = alt_blk[192:]
                struct.pack_into("<H", blk, 206, ch_src)
                challenge_updated += 1
            write_tr3d(tid, bytes(blk))

        gym_summaries.append({
            "id": tid,
            "gym_order": int(gym["gym_order"]),
            "name": gym["name"],
            "city": gym["city"],
            "cap": cap,
            "party_size": len(mons),
            "min_lv": min(lvs),
            "max_lv": max(lvs),
        })

    # 2. Curated Silver #1 & Silver #2 Rivals
    for rival in spec["rivals"]:
        tid = int(rival["id"])
        if tid in excluded or tid in postgame:
            raise ValueError(f"Rival {tid} overlaps excluded/postgame set")
        touched_ids.add(tid)

        hdr, party_blob, mons, cats = _encode_curated_trainer(
            trd_files[tid], rival, rival["pokemon"], lookup, n016, n021.files
        )
        trd_files[tid] = hdr
        trp_files[tid] = party_blob

        lvs = [lv for _, lv in mons]
        cap = int(rival["cap"])
        if max(lvs) > cap:
            out_of_band.append(f"Rival {rival['name']} ({tid}) ace Lv {max(lvs)} > cap {cap}")
        for (sp, lv), mon in zip(mons, rival["pokemon"]):
            fm = int(mon.get("form", 0))
            if deevolve_species_for_level(sp, fm, lv, pre_evo) != (sp, fm):
                out_of_band.append(f"Rival {rival['name']} ({tid}) species {sp} (form {fm}) over-evolved for Lv {lv}")

        if tr3d_buf is not None:
            blk = bytearray(
                build_tr3d_trainer_block(sp_stats, mons, is_boss=True, is_johto_boss=False, categories=cats)
            )
            ch_src = tr3d_challenge_source(tid) or int(rival.get("challenge_party_id", 0))
            if ch_src and rival.get("challenge_pokemon"):
                validate_writable_tid(ch_src, is_challenge=True)
                ensure_trainer_slot(ch_src)
                ch_hdr, ch_party, ch_mons, ch_cats = _encode_curated_trainer(
                    trd_files[tid], rival, rival["challenge_pokemon"], lookup, n016, n021.files
                )
                trd_files[ch_src] = ch_hdr
                trp_files[ch_src] = ch_party
                alt_blk = build_tr3d_trainer_block(
                    sp_stats, ch_mons, is_boss=True, is_johto_boss=False, categories=ch_cats
                )
                write_tr3d(ch_src, alt_blk)
                blk[192:] = alt_blk[192:]
                struct.pack_into("<H", blk, 206, ch_src)
                challenge_updated += 1
            write_tr3d(tid, bytes(blk))

        rival_summaries.append({
            "id": tid,
            "name": rival["name"],
            "location": rival["location"],
            "cap": cap,
            "party_size": len(mons),
            "min_lv": min(lvs),
            "max_lv": max(lvs),
        })

    # 2b. Curated Act III Story & Siege Cutscene Battles (Mahogany/Blackthorn Patrols, Proton, Ilex Sentries, Giovanni)
    for sboss in spec.get("story_bosses", []):
        tid = int(sboss["id"])
        if tid in excluded or tid in postgame:
            raise ValueError(f"Story boss {tid} overlaps excluded/postgame set")
        if tid in touched_ids:
            raise ValueError(f"Duplicate trainer ID {tid} in story_bosses")
        touched_ids.add(tid)
        ensure_trainer_slot(tid)

        hdr, party_blob, mons, cats = _encode_curated_trainer(
            trd_files[tid], sboss, sboss["pokemon"], lookup, n016, n021.files
        )
        trd_files[tid] = hdr
        trp_files[tid] = party_blob

        lvs = [lv for _, lv in mons]
        cap = int(sboss["cap"])
        if max(lvs) > cap:
            out_of_band.append(f"Story battle {sboss['name']} ({tid}) ace Lv {max(lvs)} > cap {cap}")
        for (sp, lv), mon in zip(mons, sboss["pokemon"]):
            fm = int(mon.get("form", 0))
            if deevolve_species_for_level(sp, fm, lv, pre_evo) != (sp, fm):
                out_of_band.append(f"Story battle {sboss['name']} ({tid}) species {sp} (form {fm}) over-evolved for Lv {lv}")

        if "trainer_name" in sboss:
            trainer_name_overrides[tid] = str(sboss["trainer_name"])

        if tr3d_buf is not None:
            is_b = bool(sboss.get("is_boss", True))
            blk = bytearray(
                build_tr3d_trainer_block(
                    sp_stats,
                    mons,
                    is_boss=is_b,
                    is_johto_boss=False,
                    categories=cats,
                )
            )
            ch_src = tr3d_challenge_source(tid) or int(sboss.get("challenge_party_id", 0))
            if ch_src and sboss.get("challenge_pokemon"):
                validate_writable_tid(ch_src, is_challenge=True)
                ensure_trainer_slot(ch_src)
                ch_hdr, ch_party, ch_mons, ch_cats = _encode_curated_trainer(
                    trd_files[tid], sboss, sboss["challenge_pokemon"], lookup, n016, n021.files
                )
                trd_files[ch_src] = ch_hdr
                trp_files[ch_src] = ch_party
                alt_blk = build_tr3d_trainer_block(
                    sp_stats, ch_mons, is_boss=is_b, is_johto_boss=False, categories=ch_cats
                )
                write_tr3d(ch_src, alt_blk)
                blk[192:] = alt_blk[192:]
                struct.pack_into("<H", blk, 206, ch_src)
                challenge_updated += 1
            write_tr3d(tid, bytes(blk))

        story_boss_summaries.append({
            "id": tid,
            "name": sboss["name"],
            "trainer_name": sboss.get("trainer_name"),
            "trainer_class": sboss.get("trainer_class"),
            "location": sboss["location"],
            "cap": cap,
            "party_size": len(mons),
            "min_lv": min(lvs),
            "max_lv": max(lvs),
        })

    # 3. Act III Johto Route & Gym Trainers
    zone_summaries: list[dict] = []
    for zone in spec["route_and_gym_zones"]:
        z_min = int(zone["min_lv"])
        z_max = int(zone["max_lv"])
        split_cap = int(zone["split_cap"])
        z_scaled = 0
        z_deevolved = 0
        z_lo = 100
        z_hi = 0

        for raw_tid in zone["trainer_ids"]:
            tid = int(raw_tid)
            if tid in excluded or tid in postgame:
                raise ValueError(f"Route trainer {tid} in {zone['key']} overlaps excluded/postgame set")
            if tid in touched_ids:
                raise ValueError(f"Duplicate trainer ID {tid} in Option A spec")
            touched_ids.add(tid)

            new_d, new_p, mons, cats, deev = scale_route_trainer_binary(
                trd_files[tid],
                trp_files[tid],
                z_min,
                z_max,
                split_cap=split_cap,
                pre_evo=pre_evo,
                n016=n016,
                n018_files=n018.files,
                moves_files=n021.files,
                sp_stats=sp_stats,
                tid_seed=tid,
                banned_species=banned_route_species,
            )
            trd_files[tid] = new_d
            trp_files[tid] = new_p
            route_count += 1
            z_scaled += 1
            z_deevolved += deev
            deevolved_total += deev

            for sp, lv in mons:
                z_lo = min(z_lo, lv)
                z_hi = max(z_hi, lv)
                if not (0 < sp < len(lookup.species_names)):
                    out_of_band.append(
                        f"Route trainer {tid} ({zone['key']}) produced invalid base species ID {sp}"
                    )
                if not (z_min <= lv <= z_max) or lv >= split_cap:
                    out_of_band.append(
                        f"Route trainer {tid} ({zone['key']}) Lv {lv} outside [{z_min}, {z_max}] / cap {split_cap}"
                    )

            if tr3d_buf is not None:
                blk = bytearray(
                    build_tr3d_trainer_block(sp_stats, mons, is_boss=False, is_johto_boss=False, categories=cats)
                )
                ch_src = tr3d_challenge_source(tid)
                if ch_src and ch_src < len(trd_files) and len(trd_files[ch_src]) >= 4:
                    validate_writable_tid(ch_src, is_challenge=True)
                    ch_d, ch_p, ch_mons, ch_cats, ch_deev = scale_route_trainer_binary(
                        trd_files[ch_src],
                        trp_files[ch_src],
                        min(z_min + 1, split_cap - 1),
                        min(z_max + 1, split_cap - 1),
                        split_cap=split_cap,
                        pre_evo=pre_evo,
                        n016=n016,
                        n018_files=n018.files,
                        moves_files=n021.files,
                        sp_stats=sp_stats,
                        tid_seed=ch_src,
                        banned_species=banned_route_species,
                    )
                    trd_files[ch_src] = ch_d
                    trp_files[ch_src] = ch_p
                    deevolved_total += ch_deev
                    alt_blk = build_tr3d_trainer_block(
                        sp_stats, ch_mons, is_boss=False, is_johto_boss=False, categories=ch_cats
                    )
                    write_tr3d(ch_src, alt_blk)
                    blk[192:] = alt_blk[192:]
                    struct.pack_into("<H", blk, 206, ch_src)
                    challenge_updated += 1
                write_tr3d(tid, bytes(blk))

        zone_summaries.append({
            "key": zone["key"],
            "name": zone["name"],
            "gym_order": int(zone["gym_order"]),
            "split_cap": split_cap,
            "count": z_scaled,
            "min_lv": z_lo if z_scaled else 0,
            "max_lv": z_hi if z_scaled else 0,
            "deevolved": z_deevolved,
        })

    if tr3d_buf is not None:
        trp_files[-1] = bytes(tr3d_buf)

    return {
        "gym_leaders_count": len(gym_summaries),
        "rivals_count": len(rival_summaries),
        "story_bosses_count": len(story_boss_summaries),
        "route_and_gym_trainers_count": route_count,
        "total_recurved": len(gym_summaries) + len(rival_summaries) + len(story_boss_summaries) + route_count,
        "challenge_parties_updated": challenge_updated,
        "deevolved_pokemon_count": deevolved_total,
        "excluded_untouched_count": len(excluded),
        "postgame_untouched_count": len(postgame),
        "out_of_band_errors": out_of_band,
        "has_tr3d": has_tr3d,
        "gym_leaders": gym_summaries,
        "rivals": rival_summaries,
        "story_bosses": story_boss_summaries,
        "trainer_name_overrides": trainer_name_overrides,
        "zones": zone_summaries,
    }


def _find_default_rom() -> Path:
    for root in search_roots(ROOT):
        for rel in ("roms/boundless_black2.nds", "build/nds/bb2_vol2.nds", "roms/boundless_black2_enhanced.nds"):
            p = root / rel
            if p.is_file():
                return p
    raise FileNotFoundError("Could not locate roms/boundless_black2.nds in workspace or main checkout.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify Option A re-curving in memory against a ROM.")
    parser.add_argument("--rom", type=Path, default=None, help="Path to NDS ROM (default: roms/boundless_black2.nds).")
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC_PATH, help="Path to johto_option_a_trainers.json.")
    args = parser.parse_args()

    rom_path = args.rom or _find_default_rom()
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    trd_orig = list(ndspy.narc.NARC(rom.getFileByName("a/0/9/1")).files)
    trp_orig = list(ndspy.narc.NARC(rom.getFileByName("a/0/9/2")).files)
    trd_work = list(trd_orig)
    trp_work = list(trp_orig)

    spec = load_johto_option_a_spec(args.spec)
    excluded = excluded_trainer_ids(spec)
    postgame = postgame_untouched_ids(spec)

    summary = apply_johto_option_a_trainers(rom, trd_work, trp_work, spec_path=args.spec)

    # Verify excluded & postgame trainers are byte-for-byte untouched!
    untouched_violations: list[str] = []
    for tid in sorted(excluded | postgame):
        if tid < len(trd_orig) and (trd_work[tid] != trd_orig[tid] or trp_work[tid] != trp_orig[tid]):
            untouched_violations.append(f"Protected trainer {tid} was modified!")

    print(f"[johto-option-a] ROM: {rom_path}")
    print(
        f"[johto-option-a] Re-curved {summary['total_recurved']} Act III Johto trainers: "
        f"{summary['gym_leaders_count']} Gym Leaders, {summary['rivals_count']} Rivals, "
        f"{summary['route_and_gym_trainers_count']} Route/Gym Trainers "
        f"(de-evolved {summary['deevolved_pokemon_count']} mons, "
        f"TR3D={'yes' if summary['has_tr3d'] else 'no'}, "
        f"challenge_updated={summary['challenge_parties_updated']})"
    )
    print(
        f"[johto-option-a] Untouched protected sets: "
        f"{summary['excluded_untouched_count']} excluded (39 Team Flare + 2 Bell Tower Hilda/Hilbert), "
        f"{summary['postgame_untouched_count']} postgame pinnacle (incl. Route 26/27, E4+Lance, Silver #3, Cynthia, Alder, Red)"
    )
    print("\nOption A Johto Gym Leader Progression (Olivine Arrival Order):")
    for g in summary["gym_leaders"]:
        print(
            f"  Gym {g['gym_order']}: {g['name']:8s} (tr={g['id']}) @ {g['city']:15s} "
            f"| Cap {g['cap']:2d} | {g['party_size']} mons | Lv {g['min_lv']:2d}-{g['max_lv']:2d}"
        )
    print("\nOption A Johto Rivals:")
    for r in summary["rivals"]:
        print(
            f"  {r['name']:10s} (tr={r['id']}) @ {r['location']:38s} "
            f"| Cap {r['cap']:2d} | {r['party_size']} mons | Lv {r['min_lv']:2d}-{r['max_lv']:2d}"
        )

    errors = summary["out_of_band_errors"] + untouched_violations
    print(f"\n[johto-option-a] Out-of-band / invariant violations: {len(errors)}")
    for err in errors:
        print(f"  ERROR: {err}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
