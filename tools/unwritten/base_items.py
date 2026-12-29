"""Law 12a. Inventory player item sources by numeric ID in patched Vol. II data."""
import struct
from collections import defaultdict

from tools.guide.render_all_maps import (
    ZONE_ENTITY_OVERRIDES, analyze_script_entry, load_op_fmts,
)
from tools.unwritten.base_lib import ENTRALINK_FUNFEST_ZIDS


def field_sources(zones, scripts, lut):
    """Follow map references, never arbitrary bytes or orphaned pickup scripts."""
    formats = load_op_fmts()
    visited = set()
    for zid in range(zones.n_zones):
        if zid in ENTRALINK_FUNFEST_ZIDS:
            continue
        sid = struct.unpack_from('<H', zones.zdata, zid * 48 + 6)[0]
        eid = struct.unpack_from('<H', zones.zdata, zid * 48 + 22)[0]
        eid = ZONE_ENTITY_OVERRIDES.get(zid, eid)
        if eid >= len(zones.ent_narc.files):
            continue
        raw = zones.ent_narc.files[eid]
        if len(raw) < 8:
            continue
        bg, npc, warp, trigger = raw[4:8]
        offset = 8
        entries = set()
        for count, size, field in ((bg, 20, 0), (npc, 36, 10), (warp, 20, None), (trigger, 22, 0)):
            for _ in range(count):
                if field is not None and offset + size <= len(raw):
                    entry = struct.unpack_from('<H', raw, offset + field)[0]
                    if 1 <= entry < 2000:
                        entries.add(entry)
                offset += size
        if sid >= len(scripts):
            continue
        blob = scripts[sid]
        for entry in sorted(entries):
            if (sid, entry) in visited or entry * 4 > len(blob):
                continue
            visited.add((sid, entry))
            if entry * 4 > 4 + struct.unpack_from('<I', blob)[0]:
                continue
            info = analyze_script_entry(blob, entry, formats, len(lut.species_names), len(lut.item_names))
            for iid, qty in info.get('items', []):
                if qty:
                    yield iid, f'zone {zid} script {sid} entry {entry}'

    for ref, (zid, _, _) in zones.locate_script_items().items():
        if zid in ENTRALINK_FUNFEST_ZIDS:
            continue
        hidden = ref >= 8000
        blob = scripts[1241 if hidden else 1240]
        start = (ref % 1000) * 4
        off = start + 4 + struct.unpack_from('<I', blob, start)[0]
        sig = (46, 42, 32768, 42, 32769) if hidden else (46, 40, 32780, 40, 32781)
        if off + 14 <= len(blob):
            lock, op, var, iid, op2, var2, qty = struct.unpack_from('<7H', blob, off)
            if (lock, op, var, op2, var2) == sig and 0 < qty <= 99:
                yield iid, f'zone {zid} pickup {ref}'


def collect_sources(lut, zones, scripts, marts, wild, personal, grottos, trades, gifts):
    sources = defaultdict(set)
    for mid, stock in marts.items():
        for iid in stock:
            sources[iid].add(f'mart {mid}')
    for iid, where in field_sources(zones, scripts, lut):
        sources[iid].add(where)
    for iid, where in special_rewards(scripts):
        sources[iid].add(where)
    for idx in wild:
        common, rare = struct.unpack_from('<2H', personal[idx], 12)
        for iid in (common, rare):
            if iid:
                sources[iid].add(f'wild personal {idx}')
    for gid, blob in enumerate(grottos):
        for iid in struct.unpack_from('<32H', blob, 0x9c):
            sources[iid].add(f'grotto {gid}')
    for index, blob in enumerate(trades):
        iid = struct.unpack_from('<I', blob, 76)[0]
        sources[iid].add(f'trade {index}')
    for gift in gifts:
        if gift['opcode'] == 0x10e:
            fid = gift['scr_id']
            iid = struct.unpack_from('<H', scripts[fid], gift['offset'] + 16)[0]
            sources[iid].add(f'gift {fid} at {gift["offset"]}')
    return sources


def special_rewards(scripts):
    """Reviewed cutscenes, common scripts and prize menus missed by the NPC walker.

    Check both the assignment and the give call. The same constants occur in
    comparisons, prices and dialogue, none of which give the player an item.
    """
    # Script -> offsets of direct grants in story scenes and shared scripts.
    direct = {56: [997], 78: [116, 230, 344], 154: [562, 808, 1090],
              664: [295], 780: [1831], 854: [4052, 4404], 1026: [52],
              1260: [1076, 1164, 1252], 1276: [687], 1288: [2823]}
    for sid, offsets in direct.items():
        for offset in offsets:
            blob = scripts[sid][offset:offset + 16]
            if len(blob) != 16:
                continue
            op = 40 if sid == 1260 else 42
            call = 2814 if sid == 1026 else 2805
            iid = struct.unpack_from('<H', blob, 4)[0]
            if blob == struct.pack('<8H', op, 0x8000, iid, op, 0x8001, 1, 28, call):
                yield iid, f'script {sid} grant at {offset}'

    # NPC challenge rewards use six arguments and call common script 2800.
    for sid, offset in ((110, 72), (122, 188), (154, 2966), (184, 60),
                        (508, 596), (914, 348), (1216, 44)):
        blob = scripts[sid][offset:offset + 44]
        if len(blob) == 44 and blob[36:] == struct.pack('<4H', 204, 0x8006, 28, 2800):
            args = list(struct.iter_unpack('<3H', blob[:36]))
            if all(pair[:2] == (42, 0x8000 + n) for n, pair in enumerate(args)) and args[1][2] == 1:
                yield args[0][2], f'script {sid} challenge at {offset}'

    # P2 Lab, Alder, Alley Game Corner and Goldenrod. Only assignments
    # feeding the indicated reward variable before its handoff qualify.
    for sid, var, give, offsets in (
        (478, 0x8022, 723, [657, 675]), (478, 0x8023, 793, [663, 681]),
        (880, 0x8026, 4203, [3760, 3784, 4010, 4042]),
        (1321, 0x8004, 1852, [1199, 1331, 1356, 1375, 1419, 1582]),
        (1569, 0x8015, 1248, [779, 815, 851]),
    ):
        blob = scripts[sid]
        qty_op = 42 if sid in (478, 1321) else 40
        if blob[give:give + 16] != struct.pack('<8H', 42, 0x8000, var, qty_op, 0x8001, 1, 28, 2805):
            continue
        for offset in offsets:
            if blob[offset:offset + 4] == struct.pack('<HH', 40, var):
                yield struct.unpack_from('<H', blob, offset + 4)[0], f'script {sid} option at {offset}'


def audit_items(names, sources, policy):
    """Require evidence for every named item outside the reviewed exclusions."""
    errors = []
    excluded = {}

    def check_id(key, name):
        iid = int(key)
        if str(iid) != key or not 0 < iid < len(names) or names[iid] != name or name == '???':
            raise ValueError(f'Invalid or renamed item #{key} {name}')
        return iid

    for group in policy['exceptions']:
        reason = group['reason']
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('An item exception needs a reason')
        if not group['items']:
            raise ValueError('Empty item exception group')
        for key, name in group['items'].items():
            iid = check_id(key, name)
            if iid in excluded:
                raise ValueError(f'Duplicate item classification #{iid} {name}')
            excluded[iid] = reason

    report = {'covered': [], 'exceptions': [], 'open_findings': [], 'unused': []}
    for iid, name in enumerate(names):
        if not iid or name == '???':
            report['unused'].append(iid)
            continue
        row = {'id': iid, 'name': name}
        evidence = sorted(sources.get(iid, ()))
        if evidence:
            report['covered'].append(dict(row, sources=evidence))
            if iid in excluded:
                errors.append(f'Remove stale classification for sourced item #{iid} {name}')
        elif iid in excluded:
            report['exceptions'].append(dict(row, reason=excluded[iid]))
        else:
            report['open_findings'].append(row)
            errors.append(f'No verified player source for #{iid} {name}')
    return report, errors


def bp_stock(rom):
    """Boundless stores the 45 BP exchange (item, price) pairs as ARM9 u32s."""
    from tools.nds.build_patch import blz_decompress
    raw_a9 = bytes(rom.arm9)
    mp_off = raw_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    a9 = blz_decompress(raw_a9) if (mp_off >= 0 and struct.unpack_from('<I', raw_a9, mp_off + 20)[0]) else raw_a9
    header = struct.pack('<8I', 46, 1, 49, 1, 47, 1, 52, 1)
    tables = []
    pos = 0
    while True:
        start = a9.find(header, pos)
        if start < 0:
            break
        tables.append(a9[start:start + 45 * 8])
        pos = start + 4
    if len(tables) != 1 or len(tables[0]) != 45 * 8:
        raise ValueError('Cannot identify the Boundless BP exchange table')
    for iid, price in struct.iter_unpack('<II', tables[0]):
        if not 0 < price <= 9999:
            raise ValueError(f'Unexpected BP price {price} for item #{iid}')
        yield iid, f'BP exchange ({price} BP)'
