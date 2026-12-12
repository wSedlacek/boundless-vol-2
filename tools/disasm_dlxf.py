import ndspy.rom, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from tools.inspect_rpm import parse_dlxf

def load_irdo():
    segs, sym_by_addr = {}, {}
    mode, cur = None, {}
    with open('ref/IRDO.yml') as f:
        for line in f:
            s = line.strip()
            if s == 'Segments:': mode = 'seg'; continue
            if s == 'Symbols:':
                if mode == 'seg' and cur: segs[cur['ID']] = cur['Name']
                mode = 'sym'; cur = {}; continue
            if mode == 'seg':
                if s.startswith('- ID:'):
                    if cur: segs[cur['ID']] = cur['Name']
                    cur = {'ID': int(s.split(':',1)[1].strip(), 16)}
                elif s.startswith('Name:'): cur['Name'] = s.split(':',1)[1].strip()
            elif mode == 'sym':
                if s.startswith('- Address:'):
                    if cur and 'Name' in cur:
                        a = cur['Address'] & ~1
                        sym_by_addr.setdefault(a, []).append((cur.get('Segment',''), cur['Name']))
                    cur = {'Address': int(s.split(':',1)[1].strip(), 16)}
                elif s.startswith('Name:'): cur['Name'] = s.split(':',1)[1].strip()
                elif s.startswith('Segment:'): cur['Segment'] = segs.get(int(s.split(':',1)[1].strip(), 16), '')
        if cur and mode == 'sym' and 'Name' in cur:
            a = cur['Address'] & ~1
            sym_by_addr.setdefault(a, []).append((cur.get('Segment',''), cur['Name']))
    return sym_by_addr

def disasm_range(dll_path, start, end, irdo=None):
    if irdo is None: irdo = load_irdo()
    rom = ndspy.rom.NintendoDSRom.fromFile('roms/cascade_white.nds')
    p = parse_dlxf(rom.files[rom.filenames.idOf(dll_path)])
    code = p['code']
    rel_at = {}
    for r in p['int_rels']:
        rel_at[r['offset']] = ('INT', r['rtype'], p['syms'][r['sym_no']])
    for r in p['imp_rels']:
        rel_at[r['offset']] = ('IMP', r['rtype'], p['syms'][r['sym_no']])

    def fmt_sym(addr):
        a = addr & ~1
        if a in irdo:
            return '/'.join(f'{seg}:{nm}' for seg, nm in irdo[a])
        return ''

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    print(f'=== {dll_path} [{start:#x} .. {end:#x}] ===')
    # Map symbols in range
    sym_starts = {s['addr']: s for s in p['syms'] if s['type'] in ('FUNC_THM', 'FUNC_ARM', 'VALUE') and start <= s['addr'] < end}
    pos = start
    while pos < end:
        if pos in sym_starts:
            s = sym_starts[pos]
            print(f'\n--- sym[{s["idx"]}] @ {pos:#x} (sz={s["size"]:#x} {s["type"]} {s["name"]}) ---')
        insns = list(md.disasm(code[pos:min(pos+4, end)], pos, count=1))
        if not insns:
            w = struct.unpack_from('<H', code, pos)[0]
            print(f'  {pos:04x}: .short {w:#06x}')
            pos += 2
            continue
        ins = insns[0]
        extra = []
        if pos in rel_at:
            kind, rtype, s = rel_at[pos]
            sn = fmt_sym(s['addr'])
            extra.append(f'{kind}:{rtype} -> sym[{s["idx"]}]={s["addr"]:#x} {s["name"]} {sn}')
        # Check pc-relative ldr
        if ins.mnemonic == 'ldr' and '[pc,' in ins.op_str:
            imm_s = ins.op_str.split('#')[-1].rstrip(']')
            imm = int(imm_s, 0)
            lit_addr = ((pos + 4) & ~3) + imm
            if lit_addr + 4 <= len(code):
                val = struct.unpack_from('<I', code, lit_addr)[0]
                rel_info = ''
                if lit_addr in rel_at:
                    kind, rtype, s = rel_at[lit_addr]
                    rel_info = f' [REL {kind}->{s["addr"]:#x} {fmt_sym(s["addr"])}]'
                else:
                    sn = fmt_sym(val)
                    if sn: rel_info = f' [{sn}]'
                extra.append(f'=[{lit_addr:#x}]={val:#010x}{rel_info}')
        ext_str = ('  ; ' + ' | '.join(extra)) if extra else ''
        print(f'  {ins.address:04x}: {ins.mnemonic:8s} {ins.op_str:24s}{ext_str}')
        pos += ins.size

if __name__ == '__main__':
    irdo = load_irdo()
    disasm_range(sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0), irdo)
