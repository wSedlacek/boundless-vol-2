"""TR3D trainer profiles shared by the trilogy pack and guide.

Every act uses Vol. II's Law 3 engine. This module only decides each trainer's tier
and reads the team from packed records or from the guide's Pokédex.
"""
import struct
from typing import NamedTuple

import ndspy.narc

from tools.unwritten.base_lib import (
    BANNED_ITEMS, BANNED_MOVES, TML1_FILE_IDX, BB2Lookup, _decode_raw_n092_party, ability_item_issue,
    build_ext_tm_bit_map, build_tm_bit_map, duplicate_species, item_issue, norm_key, parse_levelup_learnset, personal_index_for,
    read_personal, read_tml1_compat, trainer_slot_spread,
)
from tools.unwritten.base_preparation import capture_moves

Stats = tuple[int, int, int, int, int, int]

# Byte 14 of Challenge slot zero selects the alternate party.
CHALLENGE_SOURCE = 2 * 96 + 14

# Bianca loses on purpose in every act. N's castle duel closes Act I the way Iris closes Act II.
ACT_ONE_INCOMPETENT = frozenset({59, 60, 61, 491, 492, 493, 494, 495, 496, 498, 499, 500, 507, 508, 509, 594, 595, 596})
ACT_ONE_PINNACLE = frozenset({407, 567, 586, 587})


# Law 14 bans Swagger and Metronome for trainers too. The rest do nothing without a partner, a sleeper or a plan.
UNFAIR_MOVES = {norm_key(m) for m in BANNED_MOVES} | {'swagger', 'metronome'}
PARTNER_MOVES = frozenset(
    'helpinghand followme ragepowder allyswitch afteryou healpulse aromaticmist coaching decorate instruct holdhands '
    'wideguard quickguard matblock craftyshield flowershield'.split())
IDLE_MOVES = frozenset(
    'splash celebrate teleport lastresort dreameater nightmare synchronoise foresight odorsleuth miracleeye embargo '
    'healblock imprison quash telekinesis roleplay skillswap entrainment guardsplit powersplit powerswap guardswap '
    'speedswap psychoshift mirrormove captivate bestow mudsport watersport camouflage conversion conversion2 spite '
    'grudge magicroom wonderroom trick switcheroo mimic sketch assist copycat sleeptalk snore focuspunch naturalgift '
    'fling stuffcheeks swallow spitup stockpile steelroller belch lockon mindreader curse selfdestruct explosion '
    'mistyexplosion memento finalgambit healingwish lunardance gravity iondeluge electrify topsyturvy recycle '
    'corrosivegas courtchange magneticflux gearup rototiller tarshot powder'.split())
CHOICE_ITEMS = frozenset({'choiceband', 'choicespecs', 'choicescarf'})


class Member(NamedTuple):
    species: int
    level: int
    base: dict
    moves: list[tuple[str, int, int, int]]
    item: str = ''
    ability: str = ''


def act_one_tier(tid: int, *, handcrafted: bool, opening: bool) -> str:
    if opening:
        return 'opening_duel'
    if tid in ACT_ONE_INCOMPETENT:
        return 'incompetent'
    if tid in ACT_ONE_PINNACLE:
        return 'pinnacle'
    return 'iconic' if handcrafted else 'route_standard'


def act_three_tier(entry: dict) -> str:
    """Leaders, rivals and story bosses are iconic. Patrol squads are elite route teams."""
    return 'iconic' if entry.get('is_boss', True) else 'route_elite'


def difficulty_rows(party: list[Member], tier: str, diff: int) -> bytes:
    team_moves = {name for member in party for name, *_ in member.moves}
    level = max(member.level for member in party)
    rows = b''.join(trainer_slot_spread(
        member.base, member.moves, rom_species=member.species, item_nk=member.item, ability_nk=member.ability,
        team_moves_nk=team_moves, tier=tier, diff=diff, lv_ref=level, is_ace=slot == len(party) - 1,
        slot_lv=member.level,
    ) for slot, member in enumerate(party[:6]))
    return rows.ljust(96, b'\0')


def build_tr3d_trainer_block(party: list[Member], tier: str, *, challenge: list[Member] | None = None, source: int = 0) -> bytes:
    """Three difficulties of six 16-byte slots. `source` is the packed Challenge party, if it has its own."""
    if not party:
        return bytes(288)
    block = bytearray(b''.join(difficulty_rows(challenge if challenge and diff == 2 else party, tier, diff) for diff in range(3)))
    if source:
        struct.pack_into('<H', block, CHALLENGE_SOURCE, source)
    return bytes(block)


def decode_profiles(block: bytes, count: int) -> list[dict[str, list[int]]]:
    """Each slot as [nature, six IVs, six EVs] per difficulty, with Speed last as the guide shows it."""
    display = (0, 1, 2, 4, 5, 3)
    return [
        {key: [row[1], *(row[2 + i] for i in display), *(row[8 + i] for i in display)]
         for diff, key in enumerate(('easy', 'normal', 'challenge'))
         for row in [block[diff * 96 + slot * 16:diff * 96 + slot * 16 + 16]]}
        for slot in range(count)
    ]


class PackedTeams:
    """Reads the same party the game loads, so a profile cannot drift from its team."""

    def __init__(self, lookup: BB2Lookup, personal, learnsets, moves):
        self.lookup, self.personal, self.learnsets, self.moves = lookup, personal, learnsets, moves

    def party(self, header: bytes, record: bytes) -> list[Member]:
        members = []
        for slot, mon in enumerate(_decode_raw_n092_party(header, record)):
            species = mon['rom_species'] & 0x7FF
            index = personal_index_for(self.personal, species, mon['form'])
            base = read_personal(bytes(self.personal.files[index]))
            stride = len(record) // min(6, header[3])
            ability = {2: 'ability2', 3: 'ability_hidden'}.get(record[slot * stride + 1] >> 4, 'ability1')
            ids = mon['move_ids'] or capture_moves(self.learnsets.files[index], mon['level'])
            names = self.lookup
            members.append(Member(
                species, mon['level'], base,
                [(norm_key(names.move_names[m]), *(self.moves.files[m][i] for i in (0, 2, 3))) for m in ids],
                norm_key(names.item_names[mon['item_id']]) if mon['item_id'] else '',
                norm_key(names.ability_names[base[ability]]),
            ))
        return members


def power_limit(level: int) -> int:
    """Law 15c-ii: how hard a route trainer may hit early on."""
    return next((bp for top, bp in ((5, 45), (8, 55), (12, 65), (16, 70), (24, 85)) if level <= top), 255)


def pick_moves(learnset: bytes, level: int, moves, own_types=(), *, authored=(), taught=frozenset(), avoid=frozenset(),
               attacks_only: bool = False) -> list[int]:
    """Four moves a trainer's Pokémon could know. A move from its written set stays if the new level allows it.

    TMs may keep a written status or modest attack, because a strong one would outpace the level.
    """
    def attack(mid):
        return moves[mid][2] in (1, 2) and moves[mid][3] > 0

    latest = {mid: order for order, (at, mid) in enumerate(parse_levelup_learnset(learnset)) if at <= level}
    learned = sorted(latest, key=latest.get, reverse=True)
    # Species that start with nothing else still need a legal set.
    usable = [m for m in learned if m not in avoid and (attack(m) or not attacks_only)] or learned
    modest = [m for m in usable if not attack(m) or moves[m][3] <= power_limit(level)]
    usable = modest if any(map(attack, modest)) else usable
    kept = [m for m in dict.fromkeys(authored) if m in usable or (
        m in taught and m not in avoid and (attack(m) and moves[m][3] <= min(70, power_limit(level)) or not attack(m) and not attacks_only))]
    ranked = kept + [m for m in usable if m not in kept]
    chosen = ranked[:4]

    def need(wanted, count):
        for extra in filter(wanted, ranked[4:]):
            if sum(map(wanted, chosen)) >= count:
                return
            spare = [m for m in chosen if not wanted(m) and m not in kept] or [m for m in chosen if not wanted(m)]
            chosen[chosen.index(spare[-1])] = extra
    need(attack, 2)
    need(lambda m: attack(m) and moves[m][0] in own_types, 1)
    return chosen


class RouteSets:
    """Law 14 and Law 15 for the teams the tools rescale, on the cartridge the game reads."""

    def __init__(self, rom):
        self.lookup = BB2Lookup(rom)
        self.personal, self.learnsets, moves, tml = (
            ndspy.narc.NARC(rom.getFileByName(path)) for path in ('a/0/1/6', 'a/0/1/8', 'a/0/2/1', 'a/0/2/5'))
        self.moves = moves.files
        self.tml = bytes(tml.files[TML1_FILE_IDX])
        self.tms, self.extended = build_tm_bit_map(rom), build_ext_tm_bit_map(rom)
        self.names = [norm_key(name) for name in self.lookup.move_names]
        self.items = [norm_key(name) for name in self.lookup.item_names]
        self.unfair_items = {norm_key(item) for item in BANNED_ITEMS}

    def avoid(self, single: bool) -> frozenset[int]:
        names = UNFAIR_MOVES | IDLE_MOVES | (PARTNER_MOVES if single else set())
        return frozenset(i for i, name in enumerate(self.names) if name in names)

    def taught(self, index: int) -> set[int]:
        bits = bytes(self.personal.files[index])[40:]
        return {m for m, bit in self.tms.items() if bits[bit >> 3] >> (bit & 7) & 1} | read_tml1_compat(
            self.tml, index, self.extended)

    def pick(self, species: int, form: int, level: int, *, authored=(), item: int = 0, single: bool = True) -> list[int]:
        index = personal_index_for(self.personal, species, form)
        picked = pick_moves(
            self.learnsets.files[index], level, self.moves, set(self.personal.files[index][6:8]), authored=authored,
            taught=self.taught(index), avoid=self.avoid(single),
            attacks_only=self.items[item] in CHOICE_ITEMS | {'assaultvest'})
        return (picked + [0] * 4)[:4]

    def can_attack(self, species: int, form: int, level: int) -> bool:
        return any(self.moves[m][3] > 0 for m in self.pick(species, form, level) if m)

    def item_problem(self, item: int, ability_byte: int, species: int, form: int, moves: list[int]) -> str | None:
        name = self.items[item]
        if name in self.unfair_items:
            return 'banned item'
        base = read_personal(bytes(self.personal.files[personal_index_for(self.personal, species, form)]))
        ability = {2: 'ability2', 3: 'ability_hidden'}.get(ability_byte >> 4, 'ability1')
        names = [self.names[m] for m in moves if m]
        return ability_item_issue(self.lookup.ability_names[base[ability]], self.lookup.item_names[item], names) or item_issue(
            name, set(names))


def personal_stats(records: list[bytes]) -> dict[int, Stats]:
    # Cartridge order is HP, Atk, Def, Spe, SpA, SpD.
    return {personal_index: struct.unpack_from("<6B", record) for personal_index, record in enumerate(records) if len(record) >= 6}


def bw1_route_level_delta(max_lv: int, policy: dict) -> int:
    for b in policy.get("route_level_curve_deltas", []):
        if int(b["min_lv"]) <= max_lv <= int(b["max_lv"]):
            return int(b["delta"])
    return 0


def bw1_route_ace_item(max_lv: int, sp: int, sp_stats: dict[int, Stats]) -> int:
    # Pick offensive/utility held item for mid/late/postgame BW1 route trainer aces
    hp, atk, dfn, spe, spa, spd = sp_stats.get(sp, (70, 70, 70, 70, 70, 70))
    if max_lv >= 52:
        if spe >= 95 and max(atk, spa) >= 95:
            return 270  # Life Orb
        return 234 if hp + dfn + spd >= 240 else 275  # Leftovers / Focus Sash
    if max_lv >= 40:
        if atk >= spa + 10:
            return 266  # Muscle Band
        if spa >= atk + 10:
            return 267  # Wise Glasses
        return 234  # Leftovers
    if max_lv >= 28:
        return 158  # Sitrus Berry
    return 0


# Raw Black IDs. These preferences pass through the same level and TM checks
# as the rest of the route party, in both the game and the guide export.
GYM_MOVES = {
    9: (44, 249), 10: (44, 555),  # Bite, Rock Smash, Snarl
    86: (197, 44), 87: (526, 44), 88: (526, 44),
    196: (81, 884), 198: (884, 81), 199: (81, 317), 200: (884, 81),
    66: (521, 86), 67: (521, 115), 68: (521, 113), 69: (369, 521),
    168: (317, 523), 201: (201, 523), 202: (157, 91), 203: (201, 91), 95: (157, 89),
    127: (314, 366), 125: (332,), 70: (366, 314), 128: (403,), 71: (332, 211),
    215: (175,), 214: (420,), 213: (156, 175), 217: (175,), 216: (420,), 212: (115,),
    272: (279,), 267: (279,), 271: (317,), 266: (269,), 275: (184,), 265: (526,), 270: (337,),
}


def upgrade_route_party(
    trdata: bytes, trpoke_blob: bytes, sp_stats: dict[int, Stats], policy: dict, ov: dict | None = None, *,
    tid: int, lineup: list[str] | None = None, ace_level: int | None = None, fair: bool = False, sets: RouteSets | None = None,
) -> tuple[bytes, bytes, list[tuple[int, int]]]:
    """Return synchronized TRDATA and TRPOKE records and the resulting TR3D slots."""
    if lineup is not None and (len(trdata) < 4 or not trdata[3]):
        raise ValueError(f"Act I lineup {tid} has no source party")
    if len(trdata) < 4:
        return trdata, trpoke_blob, []
    out_d = bytearray(trdata)
    fmt = out_d[0]
    count = out_d[3]
    stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt)
    if stride is None or count == 0 or len(trpoke_blob) < count * stride:
        return bytes(out_d), trpoke_blob, []

    # Give the solo pivots somewhere to go and let both museum students
    # demonstrate the shield on their second Pokémon.
    if sets and count == 1 and tid in (66, 69, 86, 88):
        lead = {66: 'Magnemite', 69: 'Joltik', 86: 'Purrloin', 88: 'Patrat'}[tid]
        record = bytearray(stride)
        level = struct.unpack_from('<H', trpoke_blob, 2)[0]
        struct.pack_into('<BBHH', record, 0, 80, 16, max(1, level - 1), sets.lookup.rom_species(lead))
        trpoke_blob = bytes(record) + trpoke_blob
        count = out_d[3] = 2

    raw_mons = []
    for i in range(min(6, count)):
        lv, sp = struct.unpack_from("<HH", trpoke_blob, i * stride + 2)
        raw_mons.append((sp & 0x7FF, lv))
    if lineup is not None:
        if fair or not sets or len(lineup) != count:
            raise ValueError(f"Act I trainer {tid} cannot use lineup {lineup}")
        raw_mons = [(sets.lookup.rom_species(name), lv) for name, (_, lv) in zip(lineup, raw_mons, strict=True)]
    if repeated := duplicate_species([sp for sp, _ in raw_mons], bw1_tid=tid):
        raise ValueError(f"Act I trainer {tid} repeats species {sorted(repeated)}")
    if fair:
        return bytes(out_d), trpoke_blob, raw_mons
    max_lv = max(lv for _, lv in raw_mons)
    delta = int(ov["level_delta"]) if (ov and ov.get("level_delta")) else bw1_route_level_delta(max_lv, policy)
    if ace_level is not None:
        delta = ace_level - max_lv
    ace_sp = raw_mons[-1][0]
    ace_item = bw1_route_ace_item(max_lv + delta, ace_sp, sp_stats)

    # Promote format 0 -> 2 or 1 -> 3 if adding an ace held item to a trainer without item slots
    promote_items = ace_item > 0 and fmt in (0, 1)
    new_fmt = (fmt | 0x02) if promote_items else fmt
    if sets:
        new_fmt |= 1
    out_d[0] = new_fmt

    out_p = bytearray()
    final_mons: list[tuple[int, int]] = []
    for i in range(count):
        off = i * stride
        iv_byte, ab_byte, old_lv, sp, fm = struct.unpack_from("<BBHHH", trpoke_blob, off)
        changed = raw_mons[i][0] != (sp & 0x7FF)
        if changed:
            sp, fm, ab_byte = raw_mons[i][0], 0, 0x10
        new_lv = max(1, min(100, old_lv + delta))
        # Raise base IV byte slightly for route trainers (min 80 early, up to 200 postgame)
        iv_new = max(iv_byte, min(200, 60 + new_lv * 2))
        out_p.extend(struct.pack("<BBHHH", iv_new, ab_byte, new_lv, sp, fm))
        held = struct.unpack_from("<H", trpoke_blob, off + 8)[0] if fmt & 2 and not changed else 0
        if i == count - 1 and not held:
            held = ace_item
        moves = struct.unpack_from("<4H", trpoke_blob, off + stride - 8) if fmt & 1 and not changed else ()
        if sets:
            authored = [*GYM_MOVES.get(tid, ()), *(m for m in moves if m)]
            moves = sets.pick(sp & 0x7FF, fm, new_lv, authored=authored, item=held, single=out_d[2] == 0)
            if held and sets.item_problem(held, ab_byte, sp & 0x7FF, fm, moves):
                held = 0
                moves = sets.pick(sp & 0x7FF, fm, new_lv, authored=authored, single=out_d[2] == 0)
        if new_fmt & 2:
            out_p.extend(struct.pack("<H", held))
        if moves:
            out_p.extend(struct.pack("<4H", *moves))
        final_mons.append((sp & 0x7FF, new_lv))
    return bytes(out_d), bytes(out_p), final_mons
