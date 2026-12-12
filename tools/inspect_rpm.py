import struct, sys, ndspy.rom

REL_TYPES = {
    0: 'OFFSET',
    1: 'THUMB_BL',
    2: 'ARM_BL',
    3: 'THUMB_B',
    4: 'ARM_B',
    5: 'FULL_COPY',
    6: 'THUMB_B_SAFESTACK',
}
SYM_TYPES = {0: 'NULL', 1: 'VALUE', 2: 'FUNC_ARM', 3: 'FUNC_THM', 4: 'SECTION'}

def parse_dlxf(data):
    magic, size, exec_off, rsv, prev_m, next_m = struct.unpack_from('<4s5I', data, 0)
    assert magic in (b'DLXF', b'RPM0'), f'Bad magic {magic}'
    # DllExec at exec_off
    emagic, ver, info_rel, bss_size, hdr_size = struct.unpack_from('<4s4I', data, exec_off)
    assert emagic == b'DLXH', f'Bad exec magic {emagic}'
    info_off = exec_off + info_rel
    imagic, sym_rel, rel_rel, str_rel, code_rel, code_size, init_rel, fini_rel, meta_rel = struct.unpack_from('<4s8I', data, info_off)
    assert imagic == b'INFO', f'Bad info magic {imagic}'

    def rel_ptr(r):
        return None if r in (0, 0xFFFFFFFF) else exec_off + r

    str_off = rel_ptr(str_rel)
    def get_str(ofs):
        if str_off is None or ofs == 0xFFFF:
            return ''
        p = str_off + 4 + ofs
        end = data.find(b'\x00', p)
        return data[p:end].decode('ascii', errors='replace')

    # Symbols
    sym_off = rel_ptr(sym_rel)
    syms = []
    sym_ext_mods = []
    if sym_off is not None:
        smagic, ext_rel, fexp, cexp, fimp, cimp, hash_rel, scount = struct.unpack_from('<4sI4HII', data, sym_off)
        assert smagic == b'SYM0'
        ext_off = rel_ptr(ext_rel)
        if ext_off is not None:
            mc = struct.unpack_from('<H', data, ext_off)[0]
            sym_ext_mods = [get_str(struct.unpack_from('<H', data, ext_off + 2 + 2*i)[0]) for i in range(mc)]
        base = sym_off + 24
        for i in range(scount):
            name_ofs, sz, addr, stype, sattr, res = struct.unpack_from('<HHIBBH', data, base + i*12)
            syms.append(dict(idx=i, name=get_str(name_ofs), size=sz, addr=addr, type=SYM_TYPES.get(stype, stype), attr=sattr))

    # Relocations
    rel_off = rel_ptr(rel_rel)
    rel_ext_mods = []
    ext_rels = []
    int_rels = []
    imp_rels = []
    if rel_off is not None:
        rmagic, base_addr, irel, iimprel, erel, emod = struct.unpack_from('<4s5I', data, rel_off)
        assert rmagic == b'REL0'
        emod_off = rel_ptr(emod)
        if emod_off is not None:
            mc = struct.unpack_from('<H', data, emod_off)[0]
            rel_ext_mods = [get_str(struct.unpack_from('<H', data, emod_off + 2 + 2*i)[0]) for i in range(mc)]
        def read_rels(r):
            off = rel_ptr(r)
            if off is None: return []
            cnt = struct.unpack_from('<I', data, off)[0]
            out = []
            for i in range(cnt):
                tgt_off, ext_idx, rtype, sym_no = struct.unpack_from('<IBBH', data, off + 4 + i*8)
                out.append(dict(offset=tgt_off, ext_idx=ext_idx, rtype=REL_TYPES.get(rtype, rtype), sym_no=sym_no))
            return out
        int_rels = read_rels(irel)
        imp_rels = read_rels(iimprel)
        ext_rels = read_rels(erel)

    code_off = code_rel if code_rel != 0xFFFFFFFF else 0x20
    # Wait: in DLXF, code is before DLXH starting at 0x20; code_rel might be signed negative!
    if False:
        code_off = exec_off + (code_rel - 0x100000000)

    return dict(
        code_off=code_off, code_size=code_size, bss_size=bss_size,
        syms=syms, sym_ext_mods=sym_ext_mods,
        rel_ext_mods=rel_ext_mods, int_rels=int_rels, imp_rels=imp_rels, ext_rels=ext_rels,
        code=data[code_off:code_off+code_size] if code_off is not None else b'',
    )

if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile('roms/cascade_white.nds')
    def list_files(folder, prefix=''):
        res = {}
        for name in folder.files:
            res[prefix + name] = folder.idOf(name)
        for name, sub in folder.folders:
            res.update(list_files(sub, prefix + name + '/'))
        return res
    files = list_files(rom.filenames)
    for fn in sorted(files):
        if not fn.startswith('patches/'):
            continue
        p = parse_dlxf(rom.files[files[fn]])
        print(f'=== {fn}: code={p["code_size"]:#x} bss={p["bss_size"]:#x} syms={len(p["syms"])} ext_rels={len(p["ext_rels"])} ===')
        for r in p['ext_rels']:
            mod = p['rel_ext_mods'][r['ext_idx']] if r['ext_idx'] < len(p['rel_ext_mods']) else f'#{r["ext_idx"]}'
            sym = p['syms'][r['sym_no']] if r['sym_no'] < len(p['syms']) else None
            sname = sym['name'] if sym and sym['name'] else (f'sym[{r["sym_no"]}]@{sym["addr"]:#x}(sz={sym["size"]:#x})' if sym else f'sym[{r["sym_no"]}]')
            print(f'  HOOK {mod:10s} @ {r["offset"]:#010x} [{r["rtype"]:16s}] -> {sname}')
