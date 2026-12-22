"""TR3D trainer profiles shared by the trilogy pack and guide."""
import struct

Stats = tuple[int, int, int, int, int, int]


def choose_nature_and_evs(stats: Stats, ev_budget: int, categories: set[int] | None = None) -> tuple[int, tuple[int, int, int, int, int, int]]:
    # Gen 5 Nature IDs: 3=Adamant(+Atk-SpA), 13=Jolly(+Spe-SpA), 15=Modest(+SpA-Atk),
    # 10=Timid(+Spe-Atk), 5=Bold(+Def-Atk), 8=Impish(+Def-SpA), 20=Calm(+SpD-Atk), 23=Careful(+SpD-SpA)
    hp, atk, dfn, spe, spa, spd = stats
    # Mixed sets retain the base-stat preference. Status moves never select a damage stat.
    attacks = (categories or set()) & {1, 2}
    physical = attacks == {1} if len(attacks) == 1 else atk >= spa
    half = min(252, ev_budget // 2)
    rem = min(252, max(0, ev_budget - half * 2))
    if max(atk, spa) >= max(dfn, spd):
        if physical:
            nat = 13 if spe >= 85 else 3
            evs = (rem, half, 0, half, 0, 0) if spe >= 65 else (half, half, rem, 0, 0, 0)
        else:
            nat = 10 if spe >= 85 else 15
            evs = (rem, 0, 0, half, half, 0) if spe >= 65 else (half, 0, 0, 0, half, rem)
    else:
        if dfn >= spd:
            nat = 8 if physical else 5
            evs = (half, 0, half, 0, 0, rem)
        else:
            nat = 23 if physical else 20
            evs = (half, 0, rem, 0, 0, half)
    return nat, evs


def build_tr3d_trainer_block(sp_stats: dict[int, Stats], mons: list[tuple[int, int]], is_boss: bool, is_johto_boss: bool = False, *, categories: list[set[int]] | None = None) -> bytes:
    # 3 diffs (0=Easy, 1=Normal, 2=Challenge) x 6 slots x 16 bytes = 288 bytes
    max_lv = max((lv for _, lv in mons), default=10)
    out = bytearray(288)
    for diff in range(3):
        if is_johto_boss:
            iv_val = (24, 31, 31)[diff]
            ev_bud = (252, 508, 508)[diff]
        elif is_boss:
            if max_lv >= 52:
                iv_val = (22, 30, 31)[diff]
                ev_bud = (180, 420, 508)[diff]
            elif max_lv >= 34:
                iv_val = (18, 26, 31)[diff]
                ev_bud = (120, 280, 440)[diff]
            else:
                iv_val = (14, 22, 28)[diff]
                ev_bud = (64, 160, 280)[diff]
        else:
            if max_lv >= 50:
                iv_val = (16, 24, 31)[diff]
                ev_bud = (80, 220, 400)[diff]
            elif max_lv >= 30:
                iv_val = (12, 18, 26)[diff]
                ev_bud = (40, 120, 240)[diff]
            else:
                iv_val = (8, 14, 20)[diff]
                ev_bud = (0, 40, 100)[diff]
        for s_idx, (sp, _lv) in enumerate(mons[:6]):
            nat, evs = choose_nature_and_evs(sp_stats.get(sp, (70, 70, 70, 70, 70, 70)), ev_bud, categories[s_idx] if categories else None)
            flags = 0x07 if ev_bud > 0 else 0x03
            off = diff * 96 + s_idx * 16
            struct.pack_into(
                "<BBBBBBBBBBBBBBH",
                out,
                off,
                flags,
                nat,
                iv_val, iv_val, iv_val, iv_val, iv_val, iv_val,
                evs[0], evs[1], evs[2], evs[3], evs[4], evs[5],
                0,
            )
    return bytes(out)


def fair_tr3d_block(count: int) -> bytes:
    # Average starter spread on every difficulty: Hardy, 15 IVs, no EVs.
    slot = struct.pack("<BBBBBBBBBBBBBBH", 0x03, 0, 15, 15, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0, 0)
    return b"".join(slot * min(6, count) + bytes(16 * (6 - min(6, count))) for _ in range(3))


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


def upgrade_route_party(
    trdata: bytes, trpoke_blob: bytes, sp_stats: dict[int, Stats], policy: dict, ov: dict | None = None, *, ace_level: int | None = None, fair: bool = False,
) -> tuple[bytes, bytes, list[tuple[int, int]]]:
    """Return synchronized TRDATA and TRPOKE records and the resulting TR3D slots."""
    if len(trdata) < 4:
        return trdata, trpoke_blob, []
    out_d = bytearray(trdata)
    fmt = out_d[0]
    count = out_d[3]
    stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt)
    if stride is None or count == 0 or len(trpoke_blob) < count * stride:
        return bytes(out_d), trpoke_blob, []

    raw_mons = []
    for i in range(min(6, count)):
        lv, sp = struct.unpack_from("<HH", trpoke_blob, i * stride + 2)
        raw_mons.append((sp & 0x7FF, lv))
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
    out_d[0] = new_fmt

    out_p = bytearray()
    final_mons: list[tuple[int, int]] = []
    for i in range(count):
        off = i * stride
        iv_byte, ab_byte, old_lv, sp, fm = struct.unpack_from("<BBHHH", trpoke_blob, off)
        new_lv = max(1, min(100, old_lv + delta))
        # Raise base IV byte slightly for route trainers (min 80 early, up to 200 postgame)
        iv_new = max(iv_byte, min(200, 60 + new_lv * 2))
        out_p.extend(struct.pack("<BBHHH", iv_new, ab_byte, new_lv, sp, fm))
        if new_fmt & 2:
            held = struct.unpack_from("<H", trpoke_blob, off + 8)[0] if fmt & 2 else 0
            if i == count - 1 and not held:
                held = ace_item
            out_p.extend(struct.pack("<H", held))
        if fmt & 1:
            out_p.extend(trpoke_blob[off + stride - 8:off + stride])
        final_mons.append((sp & 0x7FF, new_lv))
    return bytes(out_d), bytes(out_p), final_mons
