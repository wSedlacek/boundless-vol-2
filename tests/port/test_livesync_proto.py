"""Host unit tests for portable LiveSync protocol (RFC 6455 WS, RFC 6762 mDNS, Binary v4, QR)."""

from __future__ import annotations

from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / '3ds_port/nitro/include'
PROTO_C = ROOT / '3ds_port/nitro/src/platform/livesync_proto.c'
QR_C = ROOT / '3ds_port/nitro/src/platform/livesync_qr.c'


def _gf_mul(a: int, b: int) -> int:
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        a = ((a << 1) ^ 0x11D) & 0xFF if (a & 0x80) else (a << 1)
        b >>= 1
    return r


def _qr_decode_byte_mode(grid: list[list[int]]) -> str:
    """Independent ISO/IEC 18004 Version 1..4 ECC-L byte-mode decoder & RS verifier."""
    size = len(grid)
    ver_map = {21: (1, 19, 7, 0), 25: (2, 34, 10, 18), 29: (3, 55, 15, 22), 33: (4, 80, 20, 26)}
    ver, data_cw, ecc_cw, align = ver_map[size]

    # Verify both format strips agree and match BCH(15,5) for ECC-L (01)
    fmt1_coords = [(i, 8) for i in range(6)] + [(7, 8), (8, 8), (8, 7)] + [(8, 5 - i) for i in range(6)]
    fmt2_coords = [(8, size - 1 - i) for i in range(7)] + [(size - 8 + i, 8) for i in range(8)]
    fmt1 = 0
    for x, y in fmt1_coords:
        fmt1 = (fmt1 << 1) | grid[y][x]
    fmt2 = 0
    for x, y in fmt2_coords:
        fmt2 = (fmt2 << 1) | grid[y][x]
    assert fmt1 == fmt2, f'format strips mismatch: {fmt1:#06x} != {fmt2:#06x}'
    assert grid[size - 8][8] == 1, 'dark module missing'

    unmasked_fmt = fmt1 ^ 0x5412
    # Verify BCH(15,5) remainder == 0
    rem = unmasked_fmt
    for shift in range(14, 9, -1):
        if rem & (1 << shift):
            rem ^= 0x537 << (shift - 10)
    assert rem == 0, f'bad format BCH: {unmasked_fmt:#06x}'
    ecc_level = (unmasked_fmt >> 13) & 3
    mask = (unmasked_fmt >> 10) & 7
    assert ecc_level == 1, f'expected ECC-L (01), got {ecc_level}'

    # Mark function modules
    is_func = [[False] * size for _ in range(size)]
    for i in range(size):
        is_func[6][i] = True
        is_func[i][6] = True
    for cx, cy in [(3, 3), (size - 4, 3), (3, size - 4)]:
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    is_func[y][x] = True
    if align:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                is_func[align + dy][align + dx] = True
    for x, y in fmt1_coords + fmt2_coords + [(8, size - 8)]:
        is_func[y][x] = True

    def mask_bit(m: int, x: int, y: int) -> int:
        if m == 0:
            return int((x + y) % 2 == 0)
        if m == 1:
            return int(y % 2 == 0)
        if m == 2:
            return int(x % 3 == 0)
        if m == 3:
            return int((x + y) % 3 == 0)
        if m == 4:
            return int(((y // 2) + (x // 3)) % 2 == 0)
        if m == 5:
            return int(((x * y) % 2) + ((x * y) % 3) == 0)
        if m == 6:
            return int((((x * y) % 2) + ((x * y) % 3)) % 2 == 0)
        return int((((x + y) % 2) + ((x * y) % 3)) % 2 == 0)

    # Read bits in zigzag order
    bits: list[int] = []
    upward = True
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            y = (size - 1 - vert) if upward else vert
            for j in range(2):
                x = right - j
                if not is_func[y][x]:
                    bits.append(grid[y][x] ^ mask_bit(mask, x, y))
        upward = not upward
        right -= 2

    total_cw = data_cw + ecc_cw
    cw = [0] * total_cw
    for i in range(total_cw):
        val = 0
        for b in range(8):
            val = (val << 1) | bits[i * 8 + b]
        cw[i] = val

    # Verify Reed-Solomon syndromes are all 0 for alpha^0 .. alpha^(ecc_cw-1)
    alpha = 1
    for i in range(ecc_cw):
        syn = 0
        for byte in cw:
            syn = _gf_mul(syn, alpha) ^ byte
        assert syn == 0, f'RS syndrome {i} non-zero ({syn}) for V{ver}'
        alpha = _gf_mul(alpha, 2)

    # Decode byte mode
    mode = (cw[0] >> 4) & 0xF
    assert mode == 4, f'expected byte mode 4, got {mode}'
    length = ((cw[0] & 0xF) << 4) | ((cw[1] >> 4) & 0xF)
    out = bytearray()
    for i in range(length):
        hi = (cw[1 + i] & 0xF) << 4
        lo = (cw[2 + i] >> 4) & 0xF
        out.append(hi | lo)
    return out.decode('ascii')


_LS_CAPS = (
    (1 << 0, 'snapshot'), (1 << 1, 'events'), (1 << 2, 'location'),
    (1 << 3, 'battle_live'), (1 << 4, 'battle_field'), (1 << 5, 'boxes'),
    (1 << 6, 'save_export'), (1 << 7, 'otel'), (1 << 8, 'linkroom'),
    (1 << 9, 'time_sync'), (1 << 10, 'player_position'), (1 << 11, 'boundless_ext'),
    (1 << 12, 'lan_tls'), (1 << 16, 'rpc'), (1 << 17, 'input'),
    (1 << 18, 'frame_control'), (1 << 19, 'clock_override'), (1 << 20, 'rng_control'),
    (1 << 21, 'state_mutate'), (1 << 22, 'world_control'), (1 << 23, 'mock_battle'),
    (1 << 24, 'screenshot'), (1 << 25, 'anim_capture'),
)
_LS_STYLES = ('single', 'double', 'triple', 'rotation')
_LS_RESULTS = ('win', 'lose', 'flee', 'capture', 'draw')
_LS_REGIONS = ('unova', 'johto', 'league')
_LS_SEASONS = ('spring', 'summer', 'autumn', 'winter')
_LS_STARTERS = ('snivy', 'tepig', 'oshawott')


def _decode_livesync_bin(buf: bytes) -> dict:
    pos = 0

    def take(fmt: str):
        nonlocal pos
        sz = struct.calcsize(fmt)
        vals = struct.unpack_from(fmt, buf, pos)
        pos += sz
        return vals[0] if len(vals) == 1 else vals

    def take_bytes(n: int) -> bytes:
        nonlocal pos
        out = buf[pos:pos + n]
        pos += n
        return out

    def take_str8() -> str:
        n = take('<B')
        return take_bytes(n).decode('utf-8') if n else ''

    def diff_name(d: int) -> str:
        return 'easy' if d == 0 else ('challenge' if d == 2 else 'normal')

    def starter_name(s: int) -> str | None:
        return _LS_STARTERS[s] if 0 <= s < 3 else None

    def dec_mon() -> dict:
        slot, species, form, gender, level, ability, nature, flags = take('<BHBBBHBB')
        include_hp = bool(flags & (1 << 4))
        has_evs = bool(flags & (1 << 5))
        has_moves = bool(flags & (1 << 6))
        has_meta = bool(flags & (1 << 7))
        out = {
            'slot': slot, 'species': species, 'form': form, 'gender': gender,
            'level': level, 'ability': ability, 'nature': nature,
            'shiny': bool(flags & 1), 'egg': bool(flags & 2),
            'fateful': bool(flags & 4), 'hiddenAbility': bool(flags & 8),
        }
        if include_hp:
            out['hp'], out['maxHp'] = take('<HH')
        if has_meta:
            exp, pid, held, met, csteps, st, ball, fr, pk, mk = take('<IIHHHBBBBB')
            out.update({'exp': exp, 'pid': f'{pid:08x}' if pid else '', 'heldItem': held,
                        'metLocation': met, 'status': st, 'ball': ball,
                        'friendship': fr, 'pokerus': pk})
            if csteps:
                out['companionSteps'] = csteps
            if mk:
                out['markings'] = mk
        out['ivs'] = list(take_bytes(6))
        out['evs'] = list(take_bytes(6)) if has_evs else [0] * 6
        if has_moves:
            mlen = take('<B')
            out['moves'] = [take('<H') for _ in range(mlen)]
            out['pp'] = list(take_bytes(mlen))
        else:
            out['moves'], out['pp'] = [], []
        out['nickname'] = take_str8()
        out['otName'] = take_str8()
        return out

    def dec_bmon() -> dict:
        slot, act, sp, fm, g, lv, sh, fl, st, hp, mhp, ab, it, nt, t0, t1, bmf = take('<BbHBBBBBBHHHHBBBB')
        iv = list(take_bytes(6))
        out = {
            'i': slot, 'p': act, 'sp': sp, 'fm': fm, 'g': g, 'lv': lv, 'sh': sh,
            'fl': fl, 'st': st, 'h': [hp, mhp], 'ab': ab, 'it': it, 'nt': nt,
            'tp': [t0] if t0 == t1 else [t0, t1], 'iv': iv,
        }
        if bmf & (1 << 0):
            out['bs'] = [take('<H') for _ in range(5)]
        if bmf & (1 << 1):
            out['sg'] = list(take('<7b'))
        if bmf & (1 << 2):
            ml = take('<B')
            out['mv'] = [take('<H') for _ in range(ml)]
            out['pp'] = list(take_bytes(ml))
            if bmf & (1 << 3):
                out['mp'] = list(take_bytes(ml))
        if bmf & (1 << 4):
            out['ev'] = list(take_bytes(6))
        if bmf & (1 << 5):
            exp, pid, ml, bl, fr, pk = take('<IIHBBB')
            if exp:
                out['exp'] = exp
            if pid:
                out['pid'] = f'{pid:08x}'
            if ml:
                out['ml'] = ml
            if bl:
                out['bl'] = bl
            if fr:
                out['fr'] = fr
            if pk:
                out['pk'] = pk
        nk = take_str8()
        ot = take_str8()
        if nk:
            out['nk'] = nk
        if ot:
            out['ot'] = ot
        return out

    def dec_bmon_delta() -> dict:
        slot, diff = take('<BI')
        out = {'i': slot}
        if diff & (1 << 0):
            out['p'] = take('<b')
        if diff & (1 << 1):
            out['h'] = list(take('<HH'))
        if diff & (1 << 2):
            out['st'] = take('<B')
        if diff & (1 << 3):
            out['lv'] = take('<B')
        if diff & (1 << 4):
            out['sp'] = take('<H')
        if diff & (1 << 5):
            out['fm'] = take('<B')
        if diff & (1 << 6):
            out['ab'] = take('<H')
        if diff & (1 << 7):
            out['it'] = take('<H')
        if diff & (1 << 8):
            out['fl'] = take('<B')
        if diff & (1 << 9):
            t0, t1 = take('<BB')
            out['tp'] = [t0] if t0 == t1 else [t0, t1]
        if diff & (1 << 10):
            out['bs'] = [take('<H') for _ in range(5)]
        if diff & (1 << 11):
            out['sg'] = list(take('<7b'))
        if diff & (1 << 12):
            ml = take('<B')
            out['mv'] = [take('<H') for _ in range(ml)]
        if diff & (1 << 13):
            ml = take('<B')
            out['pp'] = list(take_bytes(ml))
        if diff & (1 << 14):
            ml = take('<B')
            out['mp'] = list(take_bytes(ml))
        if diff & (1 << 15):
            out['exp'] = take('<I')
        if diff & (1 << 16):
            out['g'] = take('<B')
        if diff & (1 << 17):
            out['sh'] = take('<B')
        return out

    def dec_binfo() -> dict:
        kind, style, weather, wt, ff, ac, fc, zid, turn, t0, t1, fs = take('<BBBBBBBHHHHI')
        out = {
            'kind': 'trainer' if kind == 1 else 'wild',
            'style': _LS_STYLES[style] if style < 4 else 'single',
            'zoneId': zid, 'turn': turn, 'weather': weather, 'weatherTurns': wt,
            'fieldState': fs, 'fieldFlags': ff, 'waitingForCommand': bool(ff & (1 << 4)),
            'ally': [dec_bmon() for _ in range(ac)],
            'foe': [dec_bmon() for _ in range(fc)],
        }
        if t0:
            out['trainers'] = [t0, t1] if t1 else [t0]
        return out

    m0, m1, mtype, ver, seq, sid = take('<BBBBII')
    assert (m0, m1, ver) == (0xB2, 0x4C, 4), f'bad header {(m0, m1, ver)}'
    base = {'seq': seq, 'session': f'{sid:08x}'}

    if mtype == 1:
        box_cnt, caps = take('<BI')
        platform, game, host = take_str8(), take_str8(), take_str8()
        out = {
            **base, 'type': 'hello', 'protocol': ver, 'boxCount': box_cnt,
            'capabilities': [name for bit, name in _LS_CAPS if caps & bit],
            'platform': platform, 'game': game, 'hostname': host,
        }
    elif mtype == 3:
        zid, x, y, z, facing = take('<HiiiB')
        out = {**base, 'type': 'player_position', 'zoneId': zid, 'x': x, 'y': y, 'z': z, 'facing': facing}
    elif mtype == 7:
        out = {**base, 'type': 'battle_start', **dec_binfo()}
    elif mtype == 8:
        hm = take('<B')
        out = {**base, 'type': 'battle_update'}
        if hm & 1:
            out['turn'] = take('<H')
        if hm & 2:
            out['weather'], out['weatherTurns'] = take('<BB')
        if hm & 4:
            out['fieldState'] = take('<I')
        if hm & 8:
            ff = take('<B')
            out['fieldFlags'] = ff
            out['waitingForCommand'] = bool(ff & (1 << 4))
        if hm & 16:
            n = take('<B')
            out['a'] = [dec_bmon() if take('<B') else dec_bmon_delta() for _ in range(n)]
        if hm & 32:
            n = take('<B')
            out['f'] = [dec_bmon() if take('<B') else dec_bmon_delta() for _ in range(n)]
    elif mtype == 9:
        et = take('<B')
        if et == 11:
            s, t = take('<BB')
            out = {**base, 'type': 'world_state_changed', 'season': s, 'seasonName': _LS_SEASONS[s & 3], 'timeOfDay': t}
        elif et == 9:
            wid, oldv, val = take('<HHH')
            out = {**base, 'type': 'work_changed', 'workId': wid, 'varId': wid, 'oldValue': oldv, 'value': val}
        elif et == 22:
            gid, mask = take('<BI')
            out = {**base, 'type': 'grotto_visited', 'grottoId': gid, 'visitedMask': mask}
        elif et == 23:
            tid, sp, fm, g, sh, zid = take('<BHBBBH')
            out = {**base, 'type': 'npc_trade_completed', 'tradeId': tid, 'species': sp, 'form': fm,
                   'gender': g, 'shiny': bool(sh), 'zoneId': zid}
        elif et in (14, 15):
            mon = dec_mon()
            nd, dst, bx, sl, zid = take('<BBBBH')
            out = {**base, 'type': 'pokemon_caught' if et == 14 else 'pokemon_received',
                   'pokemon': mon, 'newDex': bool(nd), 'destination': 'box' if dst == 1 else 'party',
                   'box': bx, 'slot': sl, 'zoneId': zid}
        elif et in (17, 18):
            sl, sp, fm, g, sh, zid = take('<BHBBBH')
            out = {**base, 'type': 'egg_received' if et == 17 else 'egg_hatched',
                   'slot': sl, 'species': sp, 'form': fm, 'gender': g, 'shiny': bool(sh), 'zoneId': zid}
        elif et == 6:
            st, sp, g = take('<bHB')
            out = {**base, 'type': 'starter_chosen', 'starter': starter_name(st), 'species': sp, 'gender': g}
        elif et == 16:
            sl, fsp, tsp, fm, g, sh = take('<BHHBBB')
            out = {**base, 'type': 'pokemon_evolved', 'slot': sl, 'fromSpecies': fsp,
                   'toSpecies': tsp, 'form': fm, 'gender': g, 'shiny': bool(sh)}
        elif et in (20, 21):
            iid, dl, tot, zid = take('<HiHH')
            out = {**base, 'type': 'item_obtained' if et == 20 else 'item_used',
                   'itemId': iid, 'delta': dl, 'total': tot, 'zoneId': zid}
        else:
            raise AssertionError(f'unhandled event type {et}')
    elif mtype == 2:
        in_game = take('<B')
        game = take_str8()
        assert in_game == 1
        tname = take_str8()
        tid, sid_, g, diff, st, lcap, nuz, money, psec, zid, sea, tod, sflags = take('<HHBBbBBIIHBBB')
        out = {
            **base, 'type': 'snapshot', 'inGame': True, 'game': game,
            'trainer': {'name': tname, 'tid': tid, 'sid': sid_, 'gender': g, 'money': money, 'playSeconds': psec},
            'difficulty': diff_name(diff), 'starter': starter_name(st), 'zoneId': zid,
            'season': sea, 'seasonName': _LS_SEASONS[sea & 3], 'timeOfDay': tod,
        }
        if lcap:
            out['levelCap'] = lcap
        if nuz:
            out['nuzlocke'] = True
        if sflags & 1:
            pz, px, py, pzz, pf = take('<HiiiB')
            out['playerPos'] = {'zoneId': pz, 'x': px, 'y': py, 'z': pzz, 'facing': pf}
        if sflags & 2:
            gx, gy, gz, fac, wea = take('<hhhBB')
            out['location'] = {'zoneId': zid, 'gridX': gx, 'gridY': gy, 'gridZ': gz, 'facing': fac, 'weather': wea}
        if sflags & 4:
            tb, tw = take('<BB')
            run = None
            if sflags & 8:
                fl, rm = take('<BB')
                run = {'floor': fl, 'room': rm, 'flags': [take('<I') for _ in range(5)]}
            out['tower'] = {'black': tb, 'white': tw, 'run': run}
        um, jm, flg, jlg = take('<BBBB')
        out['badges'] = {'unovaMask': um, 'johtoMask': jm, 'firstLeague': bool(flg), 'johtoLeague': bool(jlg)}
        pc = take('<B')
        out['party'] = [dec_mon() for _ in range(pc)]
        dex = {}
        if sflags & 16:
            dex['vanilla'] = {
                'caughtBytes': take_bytes(84),
                'seenMaleBytes': take_bytes(84),
                'seenFemaleBytes': take_bytes(84),
                'seenShinyMaleBytes': take_bytes(84),
                'seenShinyFemaleBytes': take_bytes(84),
                'seenFormsBytes': take_bytes(11),
                'seenFormsShinyBytes': take_bytes(11),
            }
        if sflags & 32:
            elen = take('<H')
            c = take_bytes(elen)
            sm = [take_bytes(elen) for _ in range(4)]
            fc = take('<H')
            forms = []
            for _ in range(fc):
                sp, nm, shm = take('<HII')
                forms.append({'species': sp, 'normalMask': nm, 'shinyMask': shm})
            dex['extended'] = {'caughtBytes': c, 'seenBytes': sm, 'forms': forms}
        out['dex'] = dex
        bc = take('<H')
        out['bag'] = {str(take('<H')): take('<H') for _ in range(bc)}
        tmlen = take('<B')
        if tmlen:
            out['extraTmBytes'] = take_bytes(tmlen)
        out['flags'] = {
            'standardBytes': take_bytes(take('<H')),
            'extBytes': take_bytes(take('<H')),
            'regionalBytes': take_bytes(take('<H')),
            'regionalExtraBytes': take_bytes(take('<H')),
        }
        wc = take('<H')
        out['vars'] = {take('<H'): take('<H') for _ in range(wc)}
        btot, bunl = take('<BB')
        bcnts = list(take_bytes(btot))
        bwps = list(take_bytes(btot))
        bnames = [take_str8() for _ in range(btot)]
        out['boxesMeta'] = {'total': btot, 'unlocked': bunl, 'counts': bcnts, 'wallpapers': bwps, 'names': bnames}
        sc = take('<H')
        shs = []
        for _ in range(sc):
            sp, fm, gg, bx, sl = take('<HBBBB')
            shs.append({'species': sp, 'form': fm, 'gender': gg, 'box': bx, 'slot': sl})
        ofc = take('<H')
        ofs = []
        for _ in range(ofc):
            sp, fm, sh = take('<HBB')
            ofs.append({'species': sp, 'form': fm, 'shiny': bool(sh)})
        hc = take('<H')
        ph = [take('<H') for _ in range(hc)]
        out['ownedSummary'] = {'shinies': shs, 'forms': ofs, 'pcHeldItems': ph}
        if sflags & 64:
            out['activeBattle'] = dec_binfo()
        gv, gf, cg = take('<IIb')
        out['grottos'] = {'visitedMask': gv, 'filledMask': gf, 'currentGrottoId': cg}
        xm, xc, xls, xb, xcc, xmt, xmet, xhs, ftm = take('<IHHBBBBBB')
        out['trades'] = {
            'xtransceiverCompletedMask': xm, 'xtransceiverCounter': xc,
            'xtransceiverLastSpecies': xls, 'xtransceiverBase': xb,
            'xtransceiverCallCount': xcc, 'xtransceiverMeeting': xmt,
            'xtransceiverMet': bool(xmet), 'xtransceiverHasSpecies': bool(xhs),
            'fieldTradedMask': ftm,
        }
        if sflags & 128:
            v3v, v3e, v3b, v3cs, v3ic, v3bm, v3st, v3ds, v3vm, v3vc, v3g, v3c, msc = take('<BBHBBBbBHHQQB')
            ms = [take('<H') for _ in range(msc)]
            pn = take_str8()
            fb = take_bytes(take('<H'))
            bwc = take('<H')
            bw = {take('<H'): take('<H') for _ in range(bwc)}
            out['unwritten'] = {
                'version': v3v, 'generation': v3g, 'era': 'bw1' if v3e == 1 else 'bw2',
                'bw1Started': bool(v3b & 1), 'bw1Completed': bool(v3b & 2),
                'irisCleared': bool(v3b & 4), 'campaignStage': v3cs, 'ideologyChoice': v3ic,
                'bw1BadgeMask': v3bm, 'bw1Starter': starter_name(v3st),
                'bw1MegaRingClaimed': bool(v3b & 8), 'bw1LibertyPassClaimed': bool(v3b & 16),
                'bw1E4Cleared': bool(v3b & 32), 'bw1MegaStoneCount': msc, 'bw1MegaStones': ms,
                'bw1PlayerName': pn, 'memoryLinkActive': bool(v3b & 64),
                'vaultUnlocked': bool(v3b & 128), 'vaultMonCount': v3vm,
                'vaultClaimedCount': v3vc, 'act2FractureVaultActive': bool(v3b & 256),
                'dexSnapshotFlags': v3ds, 'caughtStaticsLo': v3c & 0xFFFFFFFF,
                'caughtStaticsHi': (v3c >> 32) & 0xFFFFFFFF,
                'bw1FlagsBytes': fb, 'bw1Works': bw,
            }
    else:
        raise AssertionError(f'unhandled binary message type {mtype}')
    assert pos == len(buf), f'trailing bytes: pos={pos} len={len(buf)}'
    return out


class LiveSyncProtoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        harness = cls.tmp / 'harness.c'
        harness.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <nitro_port_livesync.h>

typedef struct BufCtx {
    char *data;
    size_t len;
    size_t cap;
} BufCtx;

static int buf_write(void *ctx, const char *s, size_t len)
{
    BufCtx *b = (BufCtx *)ctx;
    if (b->len + len + 1 > b->cap) {
        size_t ncap = (b->cap + len + 4096) * 2;
        char *p = (char *)realloc(b->data, ncap);
        if (!p) return -1;
        b->data = p;
        b->cap = ncap;
    }
    memcpy(b->data + b->len, s, len);
    b->len += len;
    b->data[b->len] = '\0';
    return 0;
}

static void print_buf_hex(const char *tag, BufCtx *b)
{
    size_t i;
    printf("%s:", tag);
    for (i = 0; i < b->len; i++) {
        printf("%02x", (unsigned)(uint8_t)b->data[i]);
    }
    putchar('\n');
    b->len = 0;
    if (b->data) b->data[0] = '\0';
}

int main(void)
{
    /* 1. RFC 6455 official handshake vector */
    char accept[32];
    assert(NitroLiveSync_WsAcceptKey("dGhlIHNhbXBsZSBub25jZQ==", accept) == 0);
    assert(strcmp(accept, "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=") == 0);

    /* 2. WS frame encode/decode + unmask */
    {
        uint8_t hdr[10];
        assert(NitroLiveSync_WsFrameHeader(hdr, 1, 1, 5) == 2);
        assert(hdr[0] == 0x81 && hdr[1] == 5);
        assert(NitroLiveSync_WsFrameHeader(hdr, 0, 1, 300) == 4);
        assert(hdr[0] == 0x01 && hdr[1] == 126 && hdr[2] == 1 && hdr[3] == 44);

        /* Masked client text frame: "Hi" with mask {0x37, 0xfa, 0x21, 0x3d} */
        uint8_t frame[8] = { 0x81, 0x82, 0x37, 0xfa, 0x21, 0x3d, 'H' ^ 0x37, 'i' ^ 0xfa };
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        assert(NitroLiveSync_WsParseFrame(frame, 4, &fin, &op, &pl, &plen, mask, &consumed) == 0);
        assert(NitroLiveSync_WsParseFrame(frame, sizeof(frame), &fin, &op, &pl, &plen, mask, &consumed) == 1);
        assert(fin == 1 && op == 1 && plen == 2 && consumed == 8);
        uint8_t decoded[3] = { pl[0], pl[1], 0 };
        NitroLiveSync_WsUnmask(decoded, 2, mask);
        assert(strcmp((const char *)decoded, "Hi") == 0);
    }

    /* 3. mDNS probe, query answer (case-insensitive), conflict detection */
    {
        uint8_t probe[128], reply[256];
        size_t plen = NitroLiveSync_MdnsBuildProbe(probe, sizeof(probe), "PoKeBw.local");
        assert(plen > 16);
        size_t rlen = 0;
        int unicast = -1;
        uint32_t ip = (10u << 24) | (0u << 16) | (0u << 8) | 46u;
        assert(NitroLiveSync_MdnsHandleQuery(probe, plen, "pokebw.local", ip, 0, reply, sizeof(reply), &rlen, &unicast) == 1);
        assert(rlen > 20 && unicast == 1);
        assert(reply[rlen - 4] == 10 && reply[rlen - 3] == 0 && reply[rlen - 2] == 0 && reply[rlen - 1] == 46);
        assert(NitroLiveSync_MdnsCheckConflict(reply, rlen, "pokebw.local") == 1);
        assert(NitroLiveSync_MdnsCheckConflict(reply, rlen, "other.local") == 0);
    }

    /* 4. Binary v4 emitters */
    BufCtx b = {0};
    assert(NitroLiveSync_WriteHelloBin(buf_write, &b, 1, 0xDEADBEEFu, "3ds", "boundless-b2", "pokebw.local", 40,
                                       NITRO_LS_CAPS_BASE) == 0);
    print_buf_hex("HELLO", &b);

    NitroLiveSyncSnapshot snap;
    memset(&snap, 0, sizeof(snap));
    snap.inGame = 1;
    strcpy(snap.game, "boundless-b2");
    strcpy(snap.trainerName, "Nate \"Ace\"");
    snap.tid = 12345;
    snap.sid = 54321;
    snap.gender = 0;
    snap.playSeconds = 7325;
    snap.money = 98765;
    snap.difficulty = 2;
    snap.starter = 2;
    snap.levelCap = 45;
    snap.nuzlocke = 1;
    snap.zoneId = 14;
    snap.hasPlayerPos = 1;
    snap.playerPos.zoneId = 14;
    snap.playerPos.x = (12 << 16) + 0x8000;
    snap.playerPos.y = 0;
    snap.playerPos.z = (25 << 16) + 0x8000;
    snap.playerPos.facing = 1;
    snap.season = 1;
    snap.timeOfDay = 2;
    snap.hasLocation = 1;
    snap.gridX = 68;
    snap.gridY = 1;
    snap.gridZ = 694;
    snap.facing = 2;
    snap.fieldWeather = 3;
    snap.unovaBadgeMask = 0xFF;
    snap.johtoBadgeMask = 0x05;
    snap.firstLeague = 1;
    snap.johtoLeague = 0;
    snap.partyCount = 1;
    snap.party[0].slot = 0;
    snap.party[0].species = 501;
    snap.party[0].form = 0;
    snap.party[0].level = 15;
    snap.party[0].shiny = 1;
    snap.party[0].markings = 5;
    snap.party[0].fateful = 1;
    snap.party[0].companionSteps = 1000;
    snap.party[0].heldItem = 656;
    snap.party[0].hp = 42;
    snap.party[0].maxHp = 45;
    strcpy(snap.party[0].nickname, "Oshawott");
    strcpy(snap.party[0].otName, "Nate");
    snap.hasVanillaDex = 1;
    snap.vanillaCaught[0] = 0x01;
    snap.vanillaSeen[2][0] = 0x01; /* shiny male */
    snap.vanillaSeenForms[0][0] = 0x03;
    snap.hasExtDex = 1;
    snap.extDexBytes = 4;
    snap.extCaught[0] = 0xAA;
    snap.extFormCount = 1;
    snap.extForms[0].species = 718;
    snap.extForms[0].normalMask = 3;
    snap.extForms[0].shinyMask = 1;
    snap.bagCount = 1;
    snap.bag[0].id = 656;
    snap.bag[0].count = 1;
    snap.extraTmLen = 2;
    snap.extraTm[0] = 0x0F;
    snap.stdFlagsLen = 2;
    snap.stdFlags[0] = 0x81;
    snap.stdWorksCount = 431;
    snap.stdWorks[0] = 0x1234;   /* local scratch 0x4000: in works.standardHex, skipped in vars */
    snap.stdWorks[0x30] = 2;     /* 0x4030 = 16432 (starter) */
    snap.stdWorks[0x189] = 4;    /* 0x4189 = 16777 (Xtransceiver counter) */
    snap.extWorksCount = 128;
    snap.extWorks[0x5A] = 2;     /* 0x505A = 20570 (Kubfu) */
    snap.highWorksCount = 64;
    snap.highWorks[0x02] = 2;    /* 0x5082 = 20610 (Cosmog) */
    snap.rgnWorksCount = 256;
    snap.rgnWorks[0x75] = 4;     /* 0x5175 = 20853 (Dragon's Den Dratini) */
    snap.grottoVisitedMask = 0x00003u;
    snap.grottoFilledMask = 0x00005u;
    snap.currentGrottoId = 1;
    snap.xtransceiverCounter = 4;
    snap.xtransceiverBase = 0;
    snap.xtransceiverCallCount = 35;
    snap.xtransceiverMeeting = 2;
    snap.xtransceiverMet = 1;
    snap.xtransceiverHasSpecies = 1;
    snap.xtransceiverLastSpecies = 506;
    snap.xtransceiverCompletedMask = 0x00000Fu;
    snap.fieldTradedMask = 0x05u;
    snap.boxesTotal = 40;
    snap.boxesUnlocked = 40;
    snap.boxOccupiedCounts[0] = 3;
    strcpy(snap.boxNames[0], "Shinies");
    snap.ownedShinyCount = 1;
    snap.ownedShinies[0].species = 501;
    snap.ownedShinies[0].gender = 1;
    snap.ownedFormCount = 1;
    snap.ownedForms[0].species = 585;
    snap.ownedForms[0].form = 2;
    snap.pcHeldItemCount = 1;
    snap.pcHeldItems[0] = 661;
    /* 4b. Snapshot with activeBattle */
    snap.hasActiveBattle = 1;
    snap.activeBattle.kind = NITRO_LS_BATTLE_WILD;
    snap.activeBattle.style = NITRO_LS_STYLE_SINGLE;
    snap.activeBattle.zoneId = 445;
    snap.activeBattle.turn = 1;
    snap.activeBattle.weather = 2;
    snap.activeBattle.weatherTurns = 5;
    snap.hasTower = 1;
    snap.towerBlack = 8;
    snap.towerWhite = 2;
    snap.towerRunning = 1;
    snap.towerFloor = 12;
    snap.towerFlags[1] = 0x80000001u;
    snap.activeBattle.fieldState = (1u << 24) | (7u << 14) | 2u;
    snap.activeBattle.fieldFlags = NITRO_LS_FIELD_TRICK_ROOM | NITRO_LS_FIELD_WAITING_CMD;
    snap.activeBattle.allyCount = 1;
    snap.activeBattle.ally[0].slot = 0;
    snap.activeBattle.ally[0].activeSlot = 0;
    snap.activeBattle.ally[0].species = 501;
    snap.activeBattle.ally[0].gender = 0;
    snap.activeBattle.ally[0].level = 15;
    snap.activeBattle.ally[0].shiny = 1;
    snap.activeBattle.ally[0].hp = 42;
    snap.activeBattle.ally[0].maxHp = 45;
    snap.activeBattle.ally[0].ability = 67;
    snap.activeBattle.ally[0].nature = 3;
    snap.activeBattle.ally[0].types[0] = 10;
    snap.activeBattle.ally[0].types[1] = 10;
    snap.activeBattle.ally[0].stats[0] = 24;
    snap.activeBattle.ally[0].stats[1] = 20;
    snap.activeBattle.ally[0].stats[2] = 26;
    snap.activeBattle.ally[0].stats[3] = 19;
    snap.activeBattle.ally[0].stats[4] = 21;
    snap.activeBattle.ally[0].moves[0] = 55;
    snap.activeBattle.ally[0].pp[0] = 25;
    snap.activeBattle.ally[0].maxPp[0] = 25;
    snap.activeBattle.ally[0].ivs[0] = 31;
    snap.activeBattle.ally[0].ivs[1] = 28;
    snap.activeBattle.ally[0].ivs[2] = 20;
    snap.activeBattle.ally[0].ivs[3] = 31;
    snap.activeBattle.ally[0].ivs[4] = 15;
    snap.activeBattle.ally[0].ivs[5] = 30;
    snap.activeBattle.foeCount = 1;
    snap.activeBattle.foe[0].slot = 0;
    snap.activeBattle.foe[0].activeSlot = 0;
    snap.activeBattle.foe[0].species = 447;
    snap.activeBattle.foe[0].gender = 1;
    snap.activeBattle.foe[0].level = 7;
    snap.activeBattle.foe[0].shiny = 1;
    snap.activeBattle.foe[0].hp = 24;
    snap.activeBattle.foe[0].maxHp = 24;
    snap.activeBattle.foe[0].ability = 39;
    snap.activeBattle.foe[0].nature = 13;
    snap.activeBattle.foe[0].types[0] = 1;
    snap.activeBattle.foe[0].types[1] = 0xFF;
    snap.activeBattle.foe[0].stats[0] = 16;
    snap.activeBattle.foe[0].stats[1] = 12;
    snap.activeBattle.foe[0].stats[2] = 11;
    snap.activeBattle.foe[0].stats[3] = 12;
    snap.activeBattle.foe[0].stats[4] = 15;
    snap.activeBattle.foe[0].moves[0] = 98;
    snap.activeBattle.foe[0].moves[1] = 68;
    snap.activeBattle.foe[0].pp[0] = 30;
    snap.activeBattle.foe[0].pp[1] = 20;
    snap.activeBattle.foe[0].maxPp[0] = 30;
    snap.activeBattle.foe[0].maxPp[1] = 20;
    snap.activeBattle.foe[0].ivs[0] = 31;
    snap.activeBattle.foe[0].ivs[1] = 31;
    snap.activeBattle.foe[0].ivs[2] = 18;
    snap.activeBattle.foe[0].ivs[3] = 4;
    snap.activeBattle.foe[0].ivs[4] = 22;
    snap.activeBattle.foe[0].ivs[5] = 31;
    snap.activeBattle.foe[0].pid = 0xCAFEBABEu;
    snap.activeBattle.foe[0].metLocation = 445;

    assert(NitroLiveSync_WriteSnapshotBin(buf_write, &b, 2, 0xDEADBEEFu, &snap) == 0);
    print_buf_hex("SNAP", &b);

    /* 4b2. Snapshot with Unwritten trilogy payload */
    snap.hasUnwritten = 1;
    snap.unwrittenVersion = 3;
    snap.unwrittenGeneration = 42;
    snap.unwrittenEra = 0;
    snap.unwrittenBw1Started = 1;
    snap.unwrittenBw1Completed = 1;
    snap.unwrittenCampaignStage = 3;
    snap.unwrittenIdeologyChoice = 1;
    snap.unwrittenIrisCleared = 0;
    snap.unwrittenBw1BadgeMask = 0xFF;
    snap.unwrittenBw1Starter = 2;
    snap.unwrittenBw1MegaRingClaimed = 1;
    snap.unwrittenBw1LibertyPassClaimed = 1;
    snap.unwrittenBw1E4Cleared = 1;
    snap.unwrittenBw1MegaStoneCount = 2;
    snap.unwrittenBw1MegaStones[0] = 698;
    snap.unwrittenBw1MegaStones[1] = 665;
    strcpy(snap.unwrittenBw1PlayerName, "Hilbert");
    snap.unwrittenMemoryLinkActive = 1;
    snap.unwrittenVaultUnlocked = 0;
    snap.unwrittenVaultMonCount = 24;
    snap.unwrittenVaultClaimedCount = 0;
    snap.unwrittenAct2FractureVaultActive = 1;
    snap.unwrittenDexSnapshotFlags = 0x0B;
    snap.unwrittenCaughtStatics = 0x0000000200000005ULL;
    snap.unwrittenBw1FlagsLen = 4;
    snap.unwrittenBw1Flags[0] = 0x03;
    snap.unwrittenBw1WorksCount = 2;
    snap.unwrittenBw1Works[0] = 0x0001;
    snap.unwrittenBw1Works[1] = 0x002A;
    assert(NitroLiveSync_WriteSnapshotBin(buf_write, &b, 20, 0xDEADBEEFu, &snap) == 0);
    print_buf_hex("SNAP_UNWRITTEN", &b);

    /* 4c. Compact battle_start + delta battle_update */
    NitroLiveSyncBattleInfo bStart, bNext;
    memset(&bStart, 0, sizeof(bStart));
    bStart.kind = NITRO_LS_BATTLE_TRAINER;
    bStart.style = NITRO_LS_STYLE_DOUBLE;
    bStart.zoneId = 14;
    bStart.turn = 1;
    bStart.trainers[0] = 108;
    bStart.allyCount = 2;
    bStart.ally[0].slot = 0;
    bStart.ally[0].activeSlot = 0;
    bStart.ally[0].species = 501;
    bStart.ally[0].gender = 0;
    bStart.ally[0].level = 15;
    bStart.ally[0].shiny = 1;
    bStart.ally[0].hp = 45;
    bStart.ally[0].maxHp = 45;
    bStart.ally[0].heldItem = 234;
    bStart.ally[0].ability = 67;
    bStart.ally[0].nature = 3;
    bStart.ally[0].types[0] = 10;
    bStart.ally[0].types[1] = 10;
    bStart.ally[0].moves[0] = 55;
    bStart.ally[0].pp[0] = 25;
    bStart.ally[0].maxPp[0] = 25;
    bStart.ally[0].ivs[0] = 31;
    strcpy(bStart.ally[0].nickname, "Shell");
    bStart.ally[1].slot = 1;
    bStart.ally[1].activeSlot = -1;
    bStart.ally[1].species = 447;
    bStart.ally[1].gender = 1;
    bStart.ally[1].level = 14;
    bStart.ally[1].hp = 38;
    bStart.ally[1].maxHp = 38;
    bStart.ally[1].ability = 39;
    bStart.ally[1].nature = 13;
    bStart.ally[1].types[0] = 1;
    bStart.ally[1].types[1] = 0xFF;

    bStart.foeCount = 2;
    bStart.foe[0].slot = 0;
    bStart.foe[0].activeSlot = 0;
    bStart.foe[0].species = 506;
    bStart.foe[0].gender = 1;
    bStart.foe[0].level = 11;
    bStart.foe[0].hp = 34;
    bStart.foe[0].maxHp = 34;
    bStart.foe[0].ability = 22;
    bStart.foe[0].nature = 3;
    bStart.foe[0].types[0] = 0;
    bStart.foe[0].types[1] = 0xFF;
    bStart.foe[0].moves[0] = 33;
    bStart.foe[0].moves[1] = 43;
    bStart.foe[0].pp[0] = 35;
    bStart.foe[0].pp[1] = 30;
    bStart.foe[0].maxPp[0] = 35;
    bStart.foe[0].maxPp[1] = 30;
    bStart.foe[0].ivs[0] = 20;
    bStart.foe[1].slot = 1;
    bStart.foe[1].activeSlot = 1;
    bStart.foe[1].species = 504;
    bStart.foe[1].gender = 0;
    bStart.foe[1].level = 13;
    bStart.foe[1].hp = 36;
    bStart.foe[1].maxHp = 36;
    bStart.foe[1].ability = 50;
    bStart.foe[1].nature = 0;
    bStart.foe[1].types[0] = 0;
    bStart.foe[1].types[1] = 0xFF;
    bStart.foe[1].moves[0] = 44;
    bStart.foe[1].pp[0] = 25;
    bStart.foe[1].maxPp[0] = 25;

    assert(NitroLiveSync_WriteBattleStartBin(buf_write, &b, 3, 0xDEADBEEFu, &bStart) == 0);
    print_buf_hex("BATTLE", &b);

    /* Identical state has no diff */
    bNext = bStart;
    assert(NitroLiveSync_BattleHasDiff(&bStart, &bNext) == 0);

    /* Damage + PP drop + status + stage boost + switch + field weather/effect produces tiny delta */
    bNext.turn = 2;
    bNext.weather = 2;
    bNext.weatherTurns = 4;
    bNext.fieldState = (1u << 24);
    bNext.fieldFlags = NITRO_LS_FIELD_GRAVITY | NITRO_LS_FIELD_WAITING_CMD;
    bNext.ally[0].activeSlot = -1;
    bNext.ally[0].pp[0] = 24;
    bNext.ally[1].activeSlot = 0;
    bNext.ally[1].stages[0] = 2;
    bNext.foe[0].hp = 12;
    bNext.foe[0].status = NITRO_LS_STATUS_PAR;
    assert(NitroLiveSync_BattleHasDiff(&bStart, &bNext) == 1);
    assert(NitroLiveSync_WriteBattleUpdateBin(buf_write, &b, 4, 0xDEADBEEFu, &bStart, &bNext) == 0);
    print_buf_hex("BUPDATE", &b);

    /* Reset stages + cure status + consume item */
    NitroLiveSyncBattleInfo bReset = bNext;
    bReset.ally[1].stages[0] = 0;
    bReset.foe[0].status = NITRO_LS_STATUS_NONE;
    bReset.ally[0].heldItem = 0;
    assert(NitroLiveSync_WriteBattleUpdateBin(buf_write, &b, 5, 0xDEADBEEFu, &bNext, &bReset) == 0);
    print_buf_hex("BRESET", &b);

    NitroLiveSyncEvent ev;

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORLD_STATE_CHANGED;
    ev.u.world.season = 3;
    ev.u.world.timeOfDay = 2;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 4, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("WORLD", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORK_CHANGED;
    ev.u.work.workId = 0x505Au;
    ev.u.work.oldValue = 1u;
    ev.u.work.value = 2u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 5, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("WORK", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_GROTTO_VISITED;
    ev.u.grotto.grottoId = 7u;
    ev.u.grotto.visitedMask = 0x00083u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 6, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("GROTTO", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_NPC_TRADE_COMPLETED;
    ev.u.npcTrade.tradeId = 12u;
    ev.u.npcTrade.species = 52u;
    ev.u.npcTrade.form = 1u;
    ev.u.npcTrade.gender = 1u;
    ev.u.npcTrade.shiny = 1u;
    ev.u.npcTrade.zoneId = 102u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 7, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("TRADE", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_CAUGHT;
    ev.u.monEvent.mon.species = 650u;
    ev.u.monEvent.mon.form = 0u;
    ev.u.monEvent.mon.gender = 1u;
    ev.u.monEvent.mon.shiny = 1u;
    ev.u.monEvent.newDex = 1u;
    ev.u.monEvent.destination = NITRO_LS_DEST_PARTY;
    ev.u.monEvent.slot = 2u;
    ev.u.monEvent.zoneId = 14u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 8, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("CATCH", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_EGG_HATCHED;
    ev.u.egg.slot = 1u;
    ev.u.egg.species = 175u;
    ev.u.egg.form = 0u;
    ev.u.egg.gender = 1u;
    ev.u.egg.shiny = 1u;
    ev.u.egg.zoneId = 439u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 9, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("EGG", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_STARTER_CHOSEN;
    ev.u.starter.starter = 2u;
    ev.u.starter.species = 501u;
    ev.u.starter.gender = 1u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 10, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("STARTER", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_EVOLVED;
    ev.u.evolve.slot = 0u;
    ev.u.evolve.fromSpecies = 501u;
    ev.u.evolve.toSpecies = 502u;
    ev.u.evolve.form = 1u;
    ev.u.evolve.gender = 0u;
    ev.u.evolve.shiny = 1u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 11, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("EVOLVE", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_ITEM_USED;
    ev.u.item.itemId = 4u;
    ev.u.item.delta = -1;
    ev.u.item.total = 9u;
    ev.u.item.zoneId = 445u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 12, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("ITEM_USED", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_ITEM_OBTAINED;
    ev.u.item.itemId = 4u;
    ev.u.item.delta = 1;
    ev.u.item.total = 10u;
    ev.u.item.zoneId = 445u;
    assert(NitroLiveSync_WriteEventBin(buf_write, &b, 13, 0xDEADBEEFu, &ev) == 0);
    print_buf_hex("ITEM_OBT", &b);

    {
        NitroLiveSyncPlayerPos ppos;
        ppos.zoneId = 427u;
        ppos.x = (18 << 16) + 0x8000;
        ppos.y = 16 << 12;
        ppos.z = (31 << 16) + 0x8000;
        ppos.facing = 3u;
        assert(NitroLiveSync_WritePlayerPosBin(buf_write, &b, 14, 0xDEADBEEFu, &ppos) == 0);
        print_buf_hex("POS", &b);
    }

    /* 5. QR encoding across versions 1..4 */
    const char *urls[] = {
        "http://10.0.0.46",
        "http://pokebw.local:8765",
        "http://192.168.100.254:8765/api/v1/live",
        "http://pokebw-2.local:8765/?mode=boundless-black-2&sync=1&box=40"
    };
    for (int u = 0; u < 4; u++) {
        uint8_t mods[NITRO_LIVESYNC_QR_MAX_SIZE * NITRO_LIVESYNC_QR_MAX_SIZE];
        int sz = NitroPort_LiveSyncEncodeQR(urls[u], mods, sizeof(mods));
        assert(sz == 21 || sz == 25 || sz == 29 || sz == 33);
        printf("QR%d:%d:", u, sz);
        for (int i = 0; i < sz * sz; i++) {
            putchar(mods[i] ? '1' : '0');
        }
        putchar('\n');
    }

    /* 6. Direct LAN TLS (*.lan.pokebw.dev) helpers */
    {
        char host[64], cert[256], key[256];
        int certReady = 0;
        uint64_t expMs = 0;

        assert(NitroLiveSync_IsRfc1918(0xC0A8012Au) == 1); /* 192.168.1.42 */
        assert(NitroLiveSync_IsRfc1918(0x0A000005u) == 1); /* 10.0.0.5 */
        assert(NitroLiveSync_IsRfc1918(0xAC100001u) == 1); /* 172.16.0.1 */
        assert(NitroLiveSync_IsRfc1918(0xAC1FFFFEu) == 1); /* 172.31.255.254 */
        assert(NitroLiveSync_IsRfc1918(0xAC0F0001u) == 0); /* 172.15.0.1 */
        assert(NitroLiveSync_IsRfc1918(0x08080808u) == 0); /* 8.8.8.8 */
        assert(NitroLiveSync_IsRfc1918(0x7F000001u) == 0); /* 127.0.0.1 */

        assert(NitroLiveSync_FormatLanTlsHost(0xC0A8012Au, "lan.pokebw.dev", host, sizeof(host)) == 0);
        assert(strcmp(host, "192-168-1-42.lan.pokebw.dev") == 0);
        assert(NitroLiveSync_FormatLanTlsHost(0x08080808u, "lan.pokebw.dev", host, sizeof(host)) != 0);

        const char *sampleResp =
            "{\"ok\":true,\"hostname\":\"192-168-1-42.lan.pokebw.dev\",\"certReady\":true,"
            "\"certExpiresAtMs\":1799999999000,"
            "\"certPem\":\"-----BEGIN CERTIFICATE-----\\nABC\\n-----END CERTIFICATE-----\\n\","
            "\"keyPem\":\"-----BEGIN PRIVATE KEY-----\\nXYZ\\n-----END PRIVATE KEY-----\\n\"}";
        assert(NitroLiveSync_ParseLanRegisterJson(sampleResp, host, sizeof(host), &certReady, &expMs,
                                                  cert, sizeof(cert), key, sizeof(key)) == 0);
        assert(strcmp(host, "192-168-1-42.lan.pokebw.dev") == 0);
        assert(certReady == 1);
        assert(expMs == 1799999999000ULL);
        assert(strcmp(cert, "-----BEGIN CERTIFICATE-----\nABC\n-----END CERTIFICATE-----\n") == 0);
        assert(strcmp(key, "-----BEGIN PRIVATE KEY-----\nXYZ\n-----END PRIVATE KEY-----\n") == 0);

        const char *pendingResp =
            "{\"ok\":true,\"hostname\":\"10-0-0-5.lan.pokebw.dev\",\"certReady\":false,\"certExpiresAtMs\":0}";
        assert(NitroLiveSync_ParseLanRegisterJson(pendingResp, host, sizeof(host), &certReady, &expMs,
                                                  cert, sizeof(cert), key, sizeof(key)) == 0);
        assert(strcmp(host, "10-0-0-5.lan.pokebw.dev") == 0);
        assert(certReady == 0);
        assert(expMs == 0);
        assert(cert[0] == '\0' && key[0] == '\0');
    }

    free(b.data);
    return 0;
}
''')
        cls.binary = cls.tmp / 'harness'
        subprocess.run(
            ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
             f'-I{INC}', str(PROTO_C), str(QR_C), str(harness), '-o', str(cls.binary)],
            check=True,
        )
        cls.output = subprocess.run([str(cls.binary)], capture_output=True, text=True, check=True).stdout.splitlines()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_binary_v4_outputs_decode_cleanly(self):
        raw_by_tag = {}
        for line in self.output:
            if ':' in line and not line.startswith('QR'):
                tag, body = line.split(':', 1)
                raw_by_tag[tag] = bytes.fromhex(body)

        # Verify exact fixed sizes of compact binary v4 frames
        self.assertEqual(len(raw_by_tag['POS']), 27)
        self.assertLess(len(raw_by_tag['BUPDATE']), 90)
        self.assertLess(len(raw_by_tag['SNAP']), 2048)

        parsed = {tag: _decode_livesync_bin(data) for tag, data in raw_by_tag.items()}

        self.assertEqual(parsed['HELLO']['type'], 'hello')
        self.assertEqual(parsed['HELLO']['protocol'], 4)
        self.assertEqual(parsed['HELLO']['platform'], '3ds')
        self.assertEqual(parsed['HELLO']['boxCount'], 40)
        self.assertEqual(
            parsed['HELLO']['capabilities'],
            [
                'snapshot', 'events', 'location', 'battle_live', 'battle_field',
                'boxes', 'save_export', 'otel', 'linkroom', 'time_sync', 'player_position',
            ],
        )
        for forbidden_cap in ('rpc', 'state_mutate', 'world_control', 'mock_battle', 'clock_override', 'rng_control'):
            self.assertNotIn(forbidden_cap, parsed['HELLO']['capabilities'])

        snap = parsed['SNAP']
        self.assertEqual(snap['trainer']['name'], 'Nate "Ace"')
        self.assertEqual(snap['trainer']['money'], 98765)
        self.assertEqual(snap['levelCap'], 45)
        self.assertTrue(snap['nuzlocke'])
        self.assertEqual(snap['location'], {'zoneId': 14, 'gridX': 68, 'gridY': 1, 'gridZ': 694, 'facing': 2, 'weather': 3})
        self.assertEqual(snap['difficulty'], 'challenge')
        self.assertEqual(snap['starter'], 'oshawott')
        self.assertEqual(snap['season'], 1)
        self.assertEqual(snap['seasonName'], 'summer')
        self.assertEqual(snap['playerPos'], {
            'zoneId': 14,
            'x': (12 << 16) + 0x8000,
            'y': 0,
            'z': (25 << 16) + 0x8000,
            'facing': 1,
        })
        self.assertEqual(parsed['POS'], {
            'seq': 14,
            'session': 'deadbeef',
            'type': 'player_position',
            'zoneId': 427,
            'x': (18 << 16) + 0x8000,
            'y': 16 << 12,
            'z': (31 << 16) + 0x8000,
            'facing': 3,
        })
        self.assertEqual(snap['badges']['unovaMask'], 255)
        self.assertEqual(snap['badges']['johtoMask'], 5)
        self.assertTrue(snap['badges']['firstLeague'])
        self.assertFalse(snap['badges']['johtoLeague'])
        self.assertEqual(snap['party'][0]['heldItem'], 656)
        self.assertTrue(snap['party'][0]['shiny'])
        self.assertTrue(snap['party'][0]['fateful'])
        self.assertEqual(snap['party'][0]['markings'], 5)
        self.assertEqual(snap['party'][0]['companionSteps'], 1000)
        self.assertEqual(snap['dex']['extended']['forms'][0], {'species': 718, 'normalMask': 3, 'shinyMask': 1})
        self.assertEqual(snap['ownedSummary']['pcHeldItems'], [661])
        self.assertEqual(snap['vars'], {
            16432: 2,
            16777: 4,
            20570: 2,
            20610: 2,
            20853: 4,
        })
        self.assertEqual(snap['grottos'], {
            'visitedMask': 3,
            'filledMask': 5,
            'currentGrottoId': 1,
        })
        self.assertEqual(snap['trades'], {
            'xtransceiverCounter': 4,
            'xtransceiverBase': 0,
            'xtransceiverCallCount': 35,
            'xtransceiverMeeting': 2,
            'xtransceiverMet': True,
            'xtransceiverHasSpecies': True,
            'xtransceiverLastSpecies': 506,
            'xtransceiverCompletedMask': 15,
            'fieldTradedMask': 5,
        })
        self.assertEqual(snap['boxesMeta']['total'], 40)
        self.assertEqual(snap['boxesMeta']['names'][0], 'Shinies')

        # Active wild battle in snapshot includes full wild & ally details + v4 field state
        self.assertEqual(snap['tower'], {'black': 8, 'white': 2, 'run': {'floor': 12, 'room': 0, 'flags': [0, 0x80000001, 0, 0, 0]}})
        ab = snap['activeBattle']
        self.assertEqual(ab['kind'], 'wild')
        self.assertEqual(ab['weather'], 2)
        self.assertEqual(ab['weatherTurns'], 5)
        self.assertEqual(ab['fieldState'], (1 << 24) | (7 << 14) | 2)
        self.assertEqual(ab['fieldFlags'], (1 << 0) | (1 << 4))
        self.assertTrue(ab['waitingForCommand'])
        self.assertNotIn('trainers', ab)  # omitted when empty
        self.assertEqual(len(ab['ally']), 1)
        self.assertEqual(len(ab['foe']), 1)
        wild = ab['foe'][0]
        self.assertEqual(wild['sp'], 447)
        self.assertEqual(wild['g'], 1)
        self.assertEqual(wild['sh'], 1)
        self.assertEqual(wild['p'], 0)
        self.assertEqual(wild['h'], [24, 24])
        self.assertEqual(wild['iv'], [31, 31, 18, 4, 22, 31])
        self.assertEqual(wild['mv'], [98, 68])
        self.assertEqual(wild['pid'], 'cafebabe')
        self.assertNotIn('ev', wild)  # all-zero EVs omitted for payload size

        battle = parsed['BATTLE']
        self.assertEqual(battle['type'], 'battle_start')
        self.assertEqual(battle['kind'], 'trainer')
        self.assertEqual(battle['style'], 'double')
        self.assertEqual(battle['turn'], 1)
        self.assertEqual(battle['trainers'], [108])
        self.assertEqual(len(battle['ally']), 2)
        self.assertEqual(len(battle['foe']), 2)
        self.assertEqual(battle['ally'][0]['p'], 0)
        self.assertEqual(battle['ally'][0]['sh'], 1)
        self.assertEqual(battle['ally'][0]['nk'], 'Shell')
        self.assertEqual(battle['ally'][1]['p'], -1)
        self.assertEqual(battle['foe'][0]['g'], 1)
        self.assertEqual(battle['foe'][0]['sh'], 0)

        # Delta update is tiny and sends only changed fields
        bupdate = parsed['BUPDATE']
        self.assertEqual(bupdate['type'], 'battle_update')
        self.assertEqual(bupdate['turn'], 2)
        self.assertEqual(bupdate['weather'], 2)
        self.assertEqual(bupdate['weatherTurns'], 4)
        self.assertEqual(bupdate['fieldState'], 1 << 24)
        self.assertEqual(bupdate['fieldFlags'], (1 << 1) | (1 << 4))
        self.assertTrue(bupdate['waitingForCommand'])
        self.assertEqual(bupdate['a'], [
            {'i': 0, 'p': -1, 'pp': [24]},
            {'i': 1, 'p': 0, 'sg': [2, 0, 0, 0, 0, 0, 0]},
        ])
        self.assertEqual(bupdate['f'], [
            {'i': 0, 'h': [12, 34], 'st': 1},
        ])

        breset = parsed['BRESET']
        self.assertEqual(breset['a'], [
            {'i': 0, 'it': 0},
            {'i': 1, 'sg': [0, 0, 0, 0, 0, 0, 0]},
        ])
        self.assertEqual(breset['f'], [
            {'i': 0, 'st': 0},
        ])

        world = parsed['WORLD']
        self.assertEqual(world['type'], 'world_state_changed')
        self.assertEqual(world['season'], 3)
        self.assertEqual(world['seasonName'], 'winter')
        self.assertEqual(world['timeOfDay'], 2)

        work = parsed['WORK']
        self.assertEqual(work['type'], 'work_changed')
        self.assertEqual(work['workId'], 0x505A)
        self.assertEqual(work['varId'], 0x505A)
        self.assertEqual(work['oldValue'], 1)
        self.assertEqual(work['value'], 2)

        grotto = parsed['GROTTO']
        self.assertEqual(grotto['type'], 'grotto_visited')
        self.assertEqual(grotto['grottoId'], 7)
        self.assertEqual(grotto['visitedMask'], 0x83)

        trade = parsed['TRADE']
        self.assertEqual(trade['type'], 'npc_trade_completed')
        self.assertEqual(trade['tradeId'], 12)
        self.assertEqual(trade['species'], 52)
        self.assertEqual(trade['form'], 1)
        self.assertEqual(trade['gender'], 1)
        self.assertTrue(trade['shiny'])
        self.assertEqual(trade['zoneId'], 102)

        catch = parsed['CATCH']
        self.assertEqual(catch['type'], 'pokemon_caught')
        self.assertEqual(catch['pokemon']['species'], 650)
        self.assertEqual(catch['pokemon']['gender'], 1)
        self.assertTrue(catch['pokemon']['shiny'])
        self.assertEqual(catch['zoneId'], 14)

        egg = parsed['EGG']
        self.assertEqual(egg['type'], 'egg_hatched')
        self.assertEqual(egg['species'], 175)
        self.assertEqual(egg['gender'], 1)
        self.assertTrue(egg['shiny'])
        self.assertEqual(egg['zoneId'], 439)

        starter = parsed['STARTER']
        self.assertEqual(starter['type'], 'starter_chosen')
        self.assertEqual(starter['starter'], 'oshawott')
        self.assertEqual(starter['species'], 501)
        self.assertEqual(starter['gender'], 1)

        evo = parsed['EVOLVE']
        self.assertEqual(evo['type'], 'pokemon_evolved')
        self.assertEqual(evo['fromSpecies'], 501)
        self.assertEqual(evo['toSpecies'], 502)
        self.assertEqual(evo['form'], 1)
        self.assertEqual(evo['gender'], 0)
        self.assertTrue(evo['shiny'])

        item_used = parsed['ITEM_USED']
        self.assertEqual(item_used['type'], 'item_used')
        self.assertEqual(item_used['itemId'], 4)
        self.assertEqual(item_used['delta'], -1)
        self.assertEqual(item_used['total'], 9)
        self.assertEqual(item_used['zoneId'], 445)

        item_obt = parsed['ITEM_OBT']
        self.assertEqual(item_obt['type'], 'item_obtained')
        self.assertEqual(item_obt['itemId'], 4)
        self.assertEqual(item_obt['delta'], 1)
        self.assertEqual(item_obt['total'], 10)
        self.assertEqual(item_obt['zoneId'], 445)

        snap = parsed['SNAP']
        self.assertEqual(snap['ownedSummary']['shinies'][0]['gender'], 1)
        self.assertNotIn('unwritten', snap)

        v3 = parsed['SNAP_UNWRITTEN']['unwritten']
        self.assertEqual(v3['version'], 3)
        self.assertEqual(v3['generation'], 42)
        self.assertEqual(v3['era'], 'bw2')
        self.assertTrue(v3['bw1Started'])
        self.assertTrue(v3['bw1Completed'])
        self.assertEqual(v3['campaignStage'], 3)
        self.assertEqual(v3['ideologyChoice'], 1)
        self.assertFalse(v3['irisCleared'])
        self.assertEqual(v3['bw1BadgeMask'], 255)
        self.assertEqual(v3['bw1Starter'], 'oshawott')
        self.assertTrue(v3['bw1MegaRingClaimed'])
        self.assertTrue(v3['bw1LibertyPassClaimed'])
        self.assertTrue(v3['bw1E4Cleared'])
        self.assertEqual(v3['bw1MegaStones'], [698, 665])
        self.assertEqual(v3['bw1PlayerName'], 'Hilbert')
        self.assertTrue(v3['memoryLinkActive'])
        self.assertTrue(v3['act2FractureVaultActive'])
        self.assertEqual(v3['vaultMonCount'], 24)
        self.assertEqual(v3['caughtStaticsLo'], 5)
        self.assertEqual(v3['caughtStaticsHi'], 2)
        self.assertEqual(v3['bw1FlagsBytes'].hex(), '03000000')
        self.assertEqual(v3['bw1Works'], {0: 1, 1: 42})

    def test_qr_codes_decode_and_pass_rs_and_bch(self):
        expected = [
            'http://10.0.0.46',
            'http://pokebw.local:8765',
            'http://192.168.100.254:8765/api/v1/live',
            'http://pokebw-2.local:8765/?mode=boundless-black-2&sync=1&box=40',
        ]
        qr_lines = [line for line in self.output if line.startswith('QR')]
        self.assertEqual(len(qr_lines), len(expected))
        for line, want in zip(qr_lines, expected):
            _, sz_s, bits = line.split(':', 2)
            sz = int(sz_s)
            grid = [[int(bits[y * sz + x]) for x in range(sz)] for y in range(sz)]
            decoded = _qr_decode_byte_mode(grid)
            self.assertEqual(decoded, want)

    def test_early_livesync_access_contracts(self):
        prep = (ROOT / 'tools/port/prepare_project.py').read_text()
        self.assertIn('patches/pokebw2/0014-livesync-and-linkroom.patch', prep)

        port08 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        self.assertIn('id == NITRO_OPT_LIVESYNC_AUTOSTART', port08)
        self.assertIn('NitroPort_LiveSyncSetEnabled(value != 0)', port08)

        p14 = (ROOT / 'patches/pokebw2/0014-livesync-and-linkroom.patch').read_text()
        # Decoupled lifecycle + persisted toggle
        self.assertIn('NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) != 0', p14)
        self.assertIn('NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == 0', p14)
        self.assertIn('NitroPort_OptionSet(NITRO_OPT_LIVESYNC_AUTOSTART, nextOn)', p14)
        # Direct LiveSync panel mode (skips C-Gear Game Sync / Wi-Fi Settings screen)
        self.assertIn('BOOL directLiveSync;', p14)
        # Pre-C-Gear standby bottom screen stays clean/untouched
        self.assertNotIn('c_gear_no_c_gear.c', p14)
        # In-game Options top-bar toggle (without adding extra scrolling rows)
        self.assertIn('ConfigPanel_ToggleLiveSync', p14)
        self.assertIn('ConfigPanelBg_UpdateLiveSyncLabel', p14)
        # Title Start Menu Game Sync Settings direct access
        self.assertIn('work->liveSyncEvent.directLiveSync = TRUE;', p14)
        self.assertIn('START_MENU_PROC_FUNCTIONS', p14)
        # Battle bag reservation/restoration must suppress spurious bag events
        self.assertIn('LiveSyncGame_BeginSuppressBagEvents', p14)
        self.assertIn('LiveSyncGame_EndSuppressBagEvents', p14)

    def test_direct_lan_only_and_low_worker_traffic_contracts(self):
        # 1. Cloud Mirror (/livesync/<token>) is completely removed across 3DS, Worker, and dev relay
        ls3ds = (ROOT / '3ds_port/nitro/src/platform/livesync_3ds.c').read_text()
        self.assertNotIn('sCloudWs', ls3ds)
        self.assertNotIn('/livesync/', ls3ds)
        self.assertNotIn('sCloudToken', ls3ds)

        relay_lib = (ROOT / 'relay/src/lib.rs').read_text()
        self.assertNotIn('/livesync/', relay_lib)
        self.assertNotIn('livesync_mirror', relay_lib)

        dev_relay = (ROOT / 'relay/dev_relay.py').read_text()
        self.assertNotIn('/livesync/', dev_relay)

        # 2. 3DS LiveSync caches wildcard TLS cert on SD and fetches via CDN-cached /api/v1/lan/cert
        #    (no 8-minute polling, no /api/v1/lan/register, and no per-IP DNS registration).
        self.assertIn('/api/v1/lan/cert', ls3ds)
        self.assertIn('LS_TLS_RENEW_LEAD_MS', ls3ds)
        self.assertNotIn('8ULL * 60ULL * 1000ULL', ls3ds)
        self.assertNotIn('/api/v1/lan/register', ls3ds)
        self.assertNotIn('NitroPort_LiveSyncRequestLanRefresh', ls3ds)

        # 3. C-Gear panel has no Cloud Mirror option or LAN discovery refresh
        p14 = (ROOT / 'patches/pokebw2/0014-livesync-and-linkroom.patch').read_text()
        self.assertNotIn('NITRO_OPT_LIVESYNC_CLOUD_MIRROR', p14)
        self.assertNotIn('NitroPort_LiveSyncRequestLanRefresh', p14)

        # 4. Worker is strictly read-only for players (delegated stateless Bunny DNS, no /lan/discover,
        #    no WAN IP hashing/storage, no CF A-record writes, CDN-cached /api/v1/lan/cert).
        relay_lan = (ROOT / 'relay/src/lan_tls.rs').read_text()
        self.assertIn('/api/v1/lan/cert', relay_lan)
        self.assertIn('default_acme_challenge_fqdn', relay_lan)
        self.assertNotIn('/api/v1/lan/discover', relay_lan)
        self.assertNotIn('wan_discover_key', relay_lan)
        self.assertNotIn('cf_dns_upsert_a', relay_lan)
        self.assertNotIn('KEY_DNS_RECORDS', relay_lan)
        self.assertTrue((ROOT / 'relay/bunny-dns/lan-tls.js').is_file())


if __name__ == '__main__':
    unittest.main()
