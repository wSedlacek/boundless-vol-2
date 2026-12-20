#!/usr/bin/env python3
"""Symbol-annotated binary diff & disassembler for Boundless Black 2 (+ Cascade).

Compares a clean Black 2 ROM against a patched Boundless Black 2 ROM, maps every
ARM9 and overlay modification to pokebw2 symbols & C source files, disassembles
every hook site and custom autoload (AL[4..7]) using devkitARM objdump with full
symbol + literal-pool annotation, and writes analysis artifacts under build/.

Only reads local ROMs; never commits ROM bytes or extracted tables to Git.
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]
from tools.workspace import resolve_upstream_dir  # noqa: E402


def _resolve_objdump() -> Path:
    devkitarm = os.environ.get("DEVKITARM")
    if devkitarm:
        cand = Path(devkitarm) / "bin" / "arm-none-eabi-objdump"
        if cand.is_file():
            return cand
    found = shutil.which("arm-none-eabi-objdump")
    if found:
        return Path(found)
    return Path("/opt/devkitpro/devkitARM/bin/arm-none-eabi-objdump")


OBJDUMP = _resolve_objdump()
POKEBW2_CFG = resolve_upstream_dir("pokebw2") / "config" / "b2_us" / "arm9"


def decompress_blz(data: bytes) -> bytes:
    """Decompress Nintendo DS backwards LZ77 (BLZ) module if footer is valid."""
    if len(data) < 12:
        return data
    extra_size = struct.unpack_from("<I", data, len(data) - 4)[0]
    header_len = data[-5]
    top_and_bottom = struct.unpack_from("<I", data, len(data) - 8)[0]
    comp_size = top_and_bottom & 0xFFFFFF
    if header_len < 8 or header_len > 0x20:
        return data
    if comp_size == 0 or comp_size > len(data) or extra_size > 0x200000:
        return data
    start_off = len(data) - comp_size
    out_len = len(data) + extra_size
    out = bytearray(out_len)
    out[:start_off] = data[:start_off]
    src = len(data) - header_len
    dst = out_len
    try:
        while src > start_off:
            src -= 1
            flags = data[src]
            for _ in range(8):
                if src <= start_off:
                    break
                if flags & 0x80:
                    if src < start_off + 2:
                        return data
                    src -= 2
                    b1, b0 = data[src + 1], data[src]
                    length = ((b1 >> 4) & 0xF) + 3
                    disp = (((b1 & 0xF) << 8) | b0) + 3
                    if dst < length or dst + disp - 1 >= out_len:
                        return data
                    for _ in range(length):
                        dst -= 1
                        out[dst] = out[dst + disp]
                else:
                    if src <= start_off or dst <= 0:
                        return data
                    src -= 1
                    dst -= 1
                    out[dst] = data[src]
                flags = (flags << 1) & 0xFF
        if dst != start_off:
            return data
    except IndexError:
        return data
    return bytes(out)


@dataclass
class RomModules:
    arm9_ram: int
    arm9_bytes: bytes
    arm9_compressed: bool
    autoloads: list[dict]
    overlays: dict[int, dict]  # ov_id -> {ram, size, bss, compressed, bytes}


def parse_nds_modules(rom_path: Path) -> RomModules:
    raw = rom_path.read_bytes()
    arm9_off, arm9_entry, arm9_ram, arm9_size = struct.unpack_from("<IIII", raw, 0x20)
    fnt_off, fnt_size, fat_off, fat_size = struct.unpack_from("<IIII", raw, 0x40)
    ov9_off, ov9_size = struct.unpack_from("<II", raw, 0x50)

    arm9_raw = raw[arm9_off : arm9_off + arm9_size]
    # Check moduleParams footer in ARM9 to see if compressed
    arm9_dec = decompress_blz(arm9_raw)
    arm9_comp = len(arm9_dec) != len(arm9_raw)

    # Parse TWL moduleParams (magic 0xDEC00621 or 0x2106C0DE) to locate autoload table
    autoloads: list[dict] = []
    # Find 0x21 0x06 0xC0 0xDE in first 0x1000 bytes of arm9_dec
    mp_pos = arm9_dec.find(b"\x21\x06\xc0\xde")
    if mp_pos != -1 and mp_pos >= 0x1C:
        # Standard Nitro moduleParams precedes magic by 0x1C:
        # +0x00 autoload_list_start, +0x04 autoload_list_end, +0x08 autoload_start
        al_start, al_end, al_data_start = struct.unpack_from("<III", arm9_dec, mp_pos - 0x1C)
        # Check TWL extended autoload entry size (16 bytes for BW2: addr, size, init, bss)
        off_list = al_start - arm9_ram
        off_end = al_end - arm9_ram
        entry_len = off_end - off_list
        stride = 16 if (entry_len % 16 == 0 and entry_len > 0) else 12
        cur_data_off = al_data_start - arm9_ram
        idx = 0
        for pos in range(off_list, off_end, stride):
            if stride == 16:
                addr, size, init_fn, bss = struct.unpack_from("<IIII", arm9_dec, pos)
            else:
                addr, size, bss = struct.unpack_from("<III", arm9_dec, pos)
                init_fn = 0
            al_bytes = arm9_dec[cur_data_off : cur_data_off + size]
            autoloads.append({
                "index": idx,
                "addr": addr,
                "size": size,
                "init_fn": init_fn,
                "bss": bss,
                "arm9_off": cur_data_off,
                "bytes": al_bytes,
            })
            cur_data_off += size
            idx += 1

    # Parse FAT
    fat_count = fat_size // 8
    fat = [struct.unpack_from("<II", raw, fat_off + i * 8) for i in range(fat_count)]

    # Parse ARM9 overlay table (32 bytes per entry)
    overlays: dict[int, dict] = {}
    ov_count = ov9_size // 32
    for i in range(ov_count):
        ov_id, ram_addr, ram_size, bss_size, sinit_s, sinit_e, file_id, flags = struct.unpack_from(
            "<IIIIIIII", raw, ov9_off + i * 32
        )
        f_start, f_end = fat[file_id]
        ov_raw = raw[f_start:f_end]
        compressed = bool(flags & 0x01000000)
        ov_dec = decompress_blz(ov_raw) if compressed else ov_raw
        overlays[ov_id] = {
            "id": ov_id,
            "ram": ram_addr,
            "size": ram_size,
            "bss": bss_size,
            "file_id": file_id,
            "compressed": compressed,
            "bytes": ov_dec,
        }

    return RomModules(
        arm9_ram=arm9_ram,
        arm9_bytes=arm9_dec,
        arm9_compressed=arm9_comp,
        autoloads=autoloads,
        overlays=overlays,
    )


@dataclass
class Symbol:
    name: str
    addr: int
    size: int
    kind: str  # 'thumb', 'arm', 'data', 'bss', etc.
    module: str  # 'arm9', 'itcm', 'ov012', etc.
    source_file: str = ""


SYM_RE = re.compile(
    r"^(\S+)\s+kind:(\w+)(?:\(([^)]*)\))?\s+addr:0x([0-9a-fA-F]+)"
)
SIZE_RE = re.compile(r"size=0x([0-9a-fA-F]+)")
DELINK_FILE_RE = re.compile(r"^(\S+\.(?:c|cpp|s|S)):$")
DELINK_SEC_RE = re.compile(r"^\s+\.(\S+)\s+start:0x([0-9a-fA-F]+)\s+end:0x([0-9a-fA-F]+)")


def load_delinks(delink_path: Path) -> list[tuple[int, int, str]]:
    ranges: list[tuple[int, int, str]] = []
    if not delink_path.is_file():
        return ranges
    cur_file = ""
    for line in delink_path.read_text(errors="replace").splitlines():
        m = DELINK_FILE_RE.match(line.strip())
        if m:
            cur_file = m.group(1)
            continue
        if cur_file:
            ms = DELINK_SEC_RE.match(line)
            if ms:
                start = int(ms.group(2), 16)
                end = int(ms.group(3), 16)
                if end > start:
                    ranges.append((start, end, cur_file))
    ranges.sort()
    return ranges


def find_source_file(ranges: list[tuple[int, int, str]], addr: int) -> str:
    idx = bisect.bisect_right(ranges, (addr, 0xFFFFFFFF, "")) - 1
    if 0 <= idx < len(ranges):
        s, e, fname = ranges[idx]
        if s <= addr < e:
            return fname
    return ""


def load_symbols_file(sym_path: Path, module: str, delinks: list[tuple[int, int, str]]) -> list[Symbol]:
    syms: list[Symbol] = []
    if not sym_path.is_file():
        return syms
    for line in sym_path.read_text(errors="replace").splitlines():
        m = SYM_RE.match(line.strip())
        if not m:
            continue
        name, kind_base, details, addr_hex = m.groups()
        addr = int(addr_hex, 16)
        size = 0
        kind = kind_base
        if details:
            sm = SIZE_RE.search(details)
            if sm:
                size = int(sm.group(1), 16)
            if "thumb" in details:
                kind = "thumb"
            elif "arm" in details:
                kind = "arm"
        src = find_source_file(delinks, addr)
        syms.append(Symbol(name=name, addr=addr, size=size, kind=kind, module=module, source_file=src))
    syms.sort(key=lambda s: s.addr)
    # Fill missing sizes from next symbol
    for i in range(len(syms)):
        if syms[i].size == 0 and i + 1 < len(syms):
            gap = syms[i + 1].addr - syms[i].addr
            if 0 < gap < 0x10000:
                syms[i].size = gap
    return syms


class SymbolIndex:
    def __init__(self) -> None:
        self.by_module: dict[str, list[Symbol]] = {}
        self.global_map: dict[int, list[Symbol]] = defaultdict(list)  # addr -> syms
        self.arm9_sorted: list[tuple[int, Symbol]] = []

    def load_all(self) -> None:
        arm9_delinks = load_delinks(POKEBW2_CFG / "delinks.txt")
        self._add_module("arm9", POKEBW2_CFG / "symbols.txt", arm9_delinks)
        for sub in ("itcm", "dtcm", "autoload_2", "autoload_3", "ltd_autoload_0"):
            d = load_delinks(POKEBW2_CFG / sub / "delinks.txt")
            self._add_module(sub, POKEBW2_CFG / sub / "symbols.txt", d)
        ov_root = POKEBW2_CFG / "overlays"
        if ov_root.is_dir():
            for ov_dir in sorted(ov_root.iterdir()):
                if ov_dir.is_dir() and ov_dir.name.startswith("ov"):
                    d = load_delinks(ov_dir / "delinks.txt")
                    self._add_module(ov_dir.name, ov_dir / "symbols.txt", d)

        # Build sorted lookup for resident symbols (arm9 + autoloads)
        res = []
        for mod in ("arm9", "itcm", "dtcm", "autoload_2", "autoload_3", "ltd_autoload_0"):
            for s in self.by_module.get(mod, []):
                res.append((s.addr, s))
        res.sort(key=lambda x: x[0])
        self.arm9_sorted = res

    def _add_module(self, mod: str, sym_path: Path, delinks: list[tuple[int, int, str]]) -> None:
        syms = load_symbols_file(sym_path, mod, delinks)
        self.by_module[mod] = syms
        for s in syms:
            self.global_map[s.addr].append(s)

    def lookup_exact(self, addr: int, prefer_module: str | None = None) -> str | None:
        # Clear Thumb bit
        a = addr & ~1
        cands = self.global_map.get(a)
        if not cands:
            return None
        if prefer_module:
            for s in cands:
                if s.module == prefer_module:
                    return s.name
        for s in cands:
            if s.module in ("arm9", "itcm", "dtcm", "autoload_2", "autoload_3"):
                return s.name
        if len(cands) == 1:
            return f"{cands[0].name} ({cands[0].module})"
        return " | ".join(f"{s.name}({s.module})" for s in cands[:3])

    def lookup_containing(self, module: str, addr: int) -> Symbol | None:
        syms = self.by_module.get(module, [])
        if not syms:
            return None
        addrs = [s.addr for s in syms]
        idx = bisect.bisect_right(addrs, addr) - 1
        if idx >= 0:
            s = syms[idx]
            end = s.addr + max(s.size, 4)
            if s.addr <= addr < end:
                return s
        return None


def objdump_disasm(data: bytes, base_addr: int, thumb: bool = True) -> list[str]:
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        tf.write(data)
        tmp = tf.name
    try:
        cmd = [
            str(OBJDUMP),
            "-D",
            "-b", "binary",
            "-m", "armv5te",
            f"--adjust-vma=0x{base_addr:08x}",
        ]
        if thumb:
            cmd.extend(["-M", "force-thumb"])
        cmd.append(tmp)
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    finally:
        os.unlink(tmp)
    lines = []
    for line in out.splitlines():
        if re.match(r"^\s*[0-9a-f]+:", line):
            lines.append(line)
    return lines


BRANCH_RE = re.compile(r"\b(blx?|b(?:\w{2})?)\s+(?:0x)?([0-9a-fA-F]{6,8})\b")
LDR_PC_RE = re.compile(r"(?:;\s*|@\s*\()0x([0-9a-fA-F]+)\b")
ADDR_LINE_RE = re.compile(r"^\s*([0-9a-fA-F]+):")


def annotate_disasm(
    lines: list[str],
    mem_bytes: bytes,
    mem_base: int,
    sym_idx: SymbolIndex,
    autoload_ranges: list[tuple[int, int, int]],
    prefer_module: str | None = None,
) -> list[str]:
    out = []
    mem_end = mem_base + len(mem_bytes)

    def resolve_target(addr: int) -> str | None:
        a = addr & ~1
        for al_idx, s, e in autoload_ranges:
            if s <= a < e:
                return f"AL{al_idx}_0x{a:08x}"
        name = sym_idx.lookup_exact(a, prefer_module=prefer_module)
        if name:
            return name
        # Check containing symbol in arm9/autoloads
        idx = bisect.bisect_right([x[0] for x in sym_idx.arm9_sorted], a) - 1
        if idx >= 0:
            sa, sym = sym_idx.arm9_sorted[idx]
            if sa <= a < sa + max(sym.size, 4):
                off = a - sa
                return f"{sym.name}+0x{off:x}" if off else sym.name
        return None

    for line in lines:
        notes = []
        bm = BRANCH_RE.search(line)
        if bm:
            tgt = int(bm.group(2), 16)
            r = resolve_target(tgt)
            if r:
                notes.append(f"-> {r}")
        lm = LDR_PC_RE.search(line)
        if lm:
            pool_addr = int(lm.group(1), 16)
            if mem_base <= pool_addr <= mem_end - 4:
                val = struct.unpack_from("<I", mem_bytes, pool_addr - mem_base)[0]
                r = resolve_target(val)
                if r:
                    notes.append(f"[=0x{val:08x} {r}]")
                else:
                    notes.append(f"[=0x{val:08x}]")
        if notes:
            out.append(f"{line}   @@ {' '.join(notes)}")
        else:
            out.append(line)
    return out


def diff_regions(a: bytes, b: bytes, base_addr: int) -> list[tuple[int, int]]:
    """Return list of (start_addr, end_addr) differing regions between a and b."""
    n = min(len(a), len(b))
    diffs: list[tuple[int, int]] = []
    i = 0
    while i < n:
        if a[i] != b[i]:
            start = i
            while i < n and a[i] != b[i]:
                i += 1
            diffs.append((base_addr + start, base_addr + i))
        else:
            i += 1
    if len(b) > len(a):
        diffs.append((base_addr + len(a), base_addr + len(b)))
    return diffs


def classify_al4_regions(al4_bytes: bytes, al4_base: int) -> dict:
    """Detect code vs data vs zero regions and function entries in AL[4]."""
    # Heuristic: scan 2-byte aligned Thumb `push {..., lr}` (0xB5xx) as function entries
    fn_addrs: list[int] = []
    for off in range(0, len(al4_bytes) - 2, 2):
        hw = struct.unpack_from("<H", al4_bytes, off)[0]
        if (hw & 0xFF00) == 0xB500:
            fn_addrs.append(al4_base + off)
    # Find ASCII strings (length >= 6)
    strings = []
    for m in re.finditer(rb"[\x20-\x7e]{6,}", al4_bytes):
        strings.append({
            "addr": f"0x{al4_base + m.start():08x}",
            "offset": f"0x{m.start():x}",
            "text": m.group(0).decode("ascii", errors="replace"),
        })
    # Find large zero blocks (>= 256 bytes)
    zero_blocks = []
    i = 0
    while i < len(al4_bytes):
        if al4_bytes[i] == 0:
            s = i
            while i < len(al4_bytes) and al4_bytes[i] == 0:
                i += 1
            if i - s >= 256:
                zero_blocks.append({"start": f"0x{al4_base + s:08x}", "end": f"0x{al4_base + i:08x}", "size": i - s})
        else:
            i += 1
    return {
        "push_lr_count": len(fn_addrs),
        "first_push_lr": f"0x{fn_addrs[0]:08x}" if fn_addrs else None,
        "last_push_lr": f"0x{fn_addrs[-1]:08x}" if fn_addrs else None,
        "strings": strings,
        "zero_blocks": zero_blocks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-rom", type=Path, required=True, help="Path to verified stock Black 2 .nds ROM")
    parser.add_argument("--hack-rom", type=Path, required=True, help="Path to patched Boundless Black 2 .nds ROM")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "boundless-analysis")
    args = parser.parse_args()

    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "overlays").mkdir(exist_ok=True)

    print("Loading pokebw2 symbols & delinks...", flush=True)
    sym_idx = SymbolIndex()
    sym_idx.load_all()
    print(f"Loaded {sum(len(v) for v in sym_idx.by_module.values())} symbols across {len(sym_idx.by_module)} modules.", flush=True)

    print(f"Parsing stock ROM: {args.stock_rom}", flush=True)
    stock = parse_nds_modules(args.stock_rom)
    print(f"Parsing hack ROM:  {args.hack_rom}", flush=True)
    hack = parse_nds_modules(args.hack_rom)

    autoload_ranges = []
    al_summary = []
    for al in hack.autoloads:
        idx = al["index"]
        s = al["addr"]
        e = s + al["size"]
        if idx >= 4:
            autoload_ranges.append((idx, s, e))
        entry = {
            "index": idx,
            "addr": f"0x{s:08x}",
            "end": f"0x{e:08x}",
            "size": al["size"],
            "bss": al["bss"],
            "init_fn": f"0x{al['init_fn']:08x}",
            "arm9_off": f"0x{al['arm9_off']:x}",
        }
        if idx in (4, 5, 6, 7, 8):
            entry["scan"] = classify_al4_regions(al["bytes"], s)
        al_summary.append(entry)

    # 1. Diff ARM9 main body (up to stock autoload_data_start to avoid double-counting autoloads)
    stock_main_end = stock.autoloads[0]["arm9_off"] if stock.autoloads else len(stock.arm9_bytes)
    hack_main_end = hack.autoloads[0]["arm9_off"] if hack.autoloads else len(hack.arm9_bytes)
    cmp_len = min(stock_main_end, hack_main_end)
    arm9_diffs = diff_regions(stock.arm9_bytes[:cmp_len], hack.arm9_bytes[:cmp_len], stock.arm9_ram)

    # Also diff stock autoloads AL[0..3] (itcm, dtcm, autoload_2, autoload_3)
    al_module_names = {0: "itcm", 1: "dtcm", 2: "autoload_2", 3: "autoload_3"}
    arm9_hook_entries = []
    call_targets: dict[str, list[str]] = defaultdict(list)

    def process_module_diffs(mod_name: str, stock_buf: bytes, hack_buf: bytes, base_addr: int, diffs: list[tuple[int, int]], out_file: Path) -> list[dict]:
        grouped: dict[str, dict] = {}
        for s_addr, e_addr in diffs:
            sym = sym_idx.lookup_containing(mod_name, s_addr)
            if sym:
                key = f"{sym.name}@0x{sym.addr:08x}"
                if key not in grouped:
                    grouped[key] = {
                        "name": sym.name,
                        "addr": sym.addr,
                        "size": max(sym.size, e_addr - sym.addr),
                        "kind": sym.kind,
                        "source_file": sym.source_file,
                        "module": mod_name,
                        "diff_ranges": [],
                        "diff_bytes": 0,
                    }
                grouped[key]["diff_ranges"].append((s_addr, e_addr))
                grouped[key]["diff_bytes"] += e_addr - s_addr
            else:
                key = f"unknown@0x{s_addr:08x}"
                grouped[key] = {
                    "name": f"UNK_0x{s_addr:08x}",
                    "addr": s_addr,
                    "size": e_addr - s_addr,
                    "kind": "data",
                    "source_file": "",
                    "module": mod_name,
                    "diff_ranges": [(s_addr, e_addr)],
                    "diff_bytes": e_addr - s_addr,
                }

        items = sorted(grouped.values(), key=lambda x: x["addr"])
        text_out = [f"=== Module {mod_name} ({len(items)} modified symbols) ===\n"]
        summary_items = []
        for it in items:
            a0 = it["addr"]
            sz = min(it["size"], len(hack_buf) - (a0 - base_addr))
            if sz <= 0:
                continue
            off = a0 - base_addr
            text_out.append(
                f"\n------------------------------------------------------------------------\n"
                f"SYMBOL: {it['name']}  module={mod_name}  addr=0x{a0:08x}  size=0x{sz:x}  "
                f"kind={it['kind']}  diff_bytes={it['diff_bytes']}  src={it['source_file'] or '(unmapped)'}\n"
                f"DIFFS:  {', '.join(f'0x{s:08x}..0x{e:08x} ({e-s}B)' for s, e in it['diff_ranges'])}\n"
            )
            targets_found = set()
            if it["kind"] in ("thumb", "arm"):
                is_thumb = it["kind"] == "thumb"
                # Disassemble around each diff range (or whole fn if <= 0x200)
                if sz <= 0x240:
                    d_s, d_e = a0, a0 + sz
                    st_lines = annotate_disasm(
                        objdump_disasm(stock_buf[off : off + sz], a0, thumb=is_thumb),
                        stock_buf, base_addr, sym_idx, autoload_ranges, prefer_module=mod_name
                    )
                    hk_lines = annotate_disasm(
                        objdump_disasm(hack_buf[off : off + sz], a0, thumb=is_thumb),
                        hack_buf, base_addr, sym_idx, autoload_ranges, prefer_module=mod_name
                    )
                    text_out.append("  [HACKED DISASM (changed lines marked with '*')]:\n")
                    st_by_addr = {}
                    for l in st_lines:
                        m = ADDR_LINE_RE.match(l)
                        if m:
                            st_by_addr[int(m.group(1), 16)] = l
                    for l in hk_lines:
                        m = ADDR_LINE_RE.match(l)
                        la = int(m.group(1), 16) if m else -1
                        changed = any(s <= la < e or s < la + 4 <= e for s, e in it["diff_ranges"])
                        mark = "*" if changed else " "
                        text_out.append(f"  {mark} {l}\n")
                        for al_m in re.finditer(r"AL[45678]_0x[0-9a-fA-F]{8}", l):
                            tname = al_m.group(0)
                            targets_found.add(tname)
                            call_targets[tname].append(f"{mod_name}:{it['name']}@0x{la:08x}")
                        if changed and la in st_by_addr:
                            text_out.append(f"    (stock: {st_by_addr[la].strip()})\n")
                else:
                    # Large function: show +/- 24 bytes around each diff range
                    for s_addr, e_addr in it["diff_ranges"]:
                        w_s = max(a0, (s_addr - 24) & ~3)
                        w_e = min(a0 + sz, (e_addr + 28 + 3) & ~3)
                        w_off = w_s - base_addr
                        st_lines = annotate_disasm(
                            objdump_disasm(stock_buf[w_off : w_off + (w_e - w_s)], w_s, thumb=is_thumb),
                            stock_buf, base_addr, sym_idx, autoload_ranges, prefer_module=mod_name
                        )
                        hk_lines = annotate_disasm(
                            objdump_disasm(hack_buf[w_off : w_off + (w_e - w_s)], w_s, thumb=is_thumb),
                            hack_buf, base_addr, sym_idx, autoload_ranges, prefer_module=mod_name
                        )
                        st_by_addr = {int(m.group(1), 16): l for l in st_lines if (m := ADDR_LINE_RE.match(l))}
                        text_out.append(f"  [WINDOW 0x{w_s:08x}..0x{w_e:08x}]:\n")
                        for l in hk_lines:
                            m = ADDR_LINE_RE.match(l)
                            la = int(m.group(1), 16) if m else -1
                            changed = (s_addr <= la < e_addr) or (s_addr < la + 4 <= e_addr)
                            mark = "*" if changed else " "
                            text_out.append(f"  {mark} {l}\n")
                            for al_m in re.finditer(r"AL[45678]_0x[0-9a-fA-F]{8}", l):
                                tname = al_m.group(0)
                                targets_found.add(tname)
                                call_targets[tname].append(f"{mod_name}:{it['name']}@0x{la:08x}")
                            if changed and la in st_by_addr:
                                text_out.append(f"    (stock: {st_by_addr[la].strip()})\n")
                        # Also inspect aligned u32s inside diff range for literal pool pointers into AL[4..7]
                        for p_addr in range(s_addr & ~3, e_addr, 4):
                            p_off = p_addr - base_addr
                            if 0 <= p_off <= len(hack_buf) - 4:
                                v = struct.unpack_from("<I", hack_buf, p_off)[0]
                                for al_idx, als, ale in autoload_ranges:
                                    if als <= (v & ~1) < ale:
                                        tname = f"AL{al_idx}_0x{v & ~1:08x}"
                                        targets_found.add(tname)
                                        call_targets[tname].append(f"{mod_name}:{it['name']}@0x{p_addr:08x}")
                                        text_out.append(f"    literal @0x{p_addr:08x} = 0x{v:08x} -> {tname}\n")
            else:
                # Data symbol diff: hex dump changed slices (up to 128 bytes each)
                for s_addr, e_addr in it["diff_ranges"]:
                    d_off = s_addr - base_addr
                    d_len = min(e_addr - s_addr, 128)
                    st_hex = stock_buf[d_off : d_off + d_len].hex(" ")
                    hk_hex = hack_buf[d_off : d_off + d_len].hex(" ")
                    text_out.append(f"  [DATA 0x{s_addr:08x}..0x{e_addr:08x} ({e_addr - s_addr}B)]:\n")
                    text_out.append(f"    stock: {st_hex}\n")
                    text_out.append(f"    hack:  {hk_hex}\n")
                    # Also print u32s if 4-byte aligned and references AL4..7
                    if (s_addr & 3) == 0 and (e_addr - s_addr) >= 4:
                        for p in range(0, e_addr - s_addr, 4):
                            if d_off + p + 4 <= len(hack_buf):
                                v = struct.unpack_from("<I", hack_buf, d_off + p)[0]
                                for al_idx, als, ale in autoload_ranges:
                                    if als <= (v & ~1) < ale:
                                        tname = f"AL{al_idx}_0x{v & ~1:08x}"
                                        targets_found.add(tname)
                                        call_targets[tname].append(f"{mod_name}:{it['name']}+0x{s_addr + p - a0:x}")
                                        text_out.append(f"    ptr +0x{s_addr + p - a0:x} -> {tname}\n")

            summary_items.append({
                "name": it["name"],
                "module": mod_name,
                "addr": f"0x{a0:08x}",
                "size": sz,
                "kind": it["kind"],
                "diff_bytes": it["diff_bytes"],
                "source_file": it["source_file"],
                "targets": sorted(targets_found),
            })

        out_file.write_text("".join(text_out))
        return summary_items

    print(f"Analyzing ARM9 ({len(arm9_diffs)} diff regions)...", flush=True)
    arm9_hook_entries.extend(
        process_module_diffs("arm9", stock.arm9_bytes, hack.arm9_bytes, stock.arm9_ram, arm9_diffs, out_dir / "arm9_hooks.txt")
    )

    for idx, mod_name in al_module_names.items():
        if idx < len(stock.autoloads) and idx < len(hack.autoloads):
            s_al = stock.autoloads[idx]
            h_al = hack.autoloads[idx]
            d = diff_regions(s_al["bytes"], h_al["bytes"], s_al["addr"])
            if d:
                print(f"Analyzing {mod_name} ({len(d)} diff regions)...", flush=True)
                arm9_hook_entries.extend(
                    process_module_diffs(mod_name, s_al["bytes"], h_al["bytes"], s_al["addr"], d, out_dir / f"{mod_name}_hooks.txt")
                )

    # 2. Diff all overlays
    ov_summary = {}
    for ov_id in sorted(hack.overlays.keys()):
        if ov_id not in stock.overlays:
            continue
        s_ov = stock.overlays[ov_id]
        h_ov = hack.overlays[ov_id]
        if s_ov["bytes"] == h_ov["bytes"]:
            continue
        mod_name = f"ov{ov_id:03d}"
        d = diff_regions(s_ov["bytes"], h_ov["bytes"], s_ov["ram"])
        items = process_module_diffs(
            mod_name, s_ov["bytes"], h_ov["bytes"], s_ov["ram"], d, out_dir / "overlays" / f"{mod_name}_hooks.txt"
        )
        ov_summary[mod_name] = {
            "ram": f"0x{h_ov['ram']:08x}",
            "stock_size": len(s_ov["bytes"]),
            "hack_size": len(h_ov["bytes"]),
            "modified_symbols": len(items),
            "total_diff_bytes": sum(x["diff_bytes"] for x in items),
            "items": items,
        }

    # 3. Full symbol-annotated disassembly of AL[4], AL[5], AL[7], AL[8]
    for al in hack.autoloads:
        idx = al["index"]
        if idx not in (4, 5, 7, 8):
            continue
        print(f"Disassembling AL[{idx}] ({al['size']} bytes at 0x{al['addr']:08x})...", flush=True)
        lines = objdump_disasm(al["bytes"], al["addr"], thumb=True)
        ann = annotate_disasm(lines, al["bytes"], al["addr"], sym_idx, autoload_ranges)
        # Insert caller headers for known entry points
        out_lines = []
        for l in ann:
            m = ADDR_LINE_RE.match(l)
            if m:
                la = int(m.group(1), 16)
                tname = f"AL{idx}_0x{la:08x}"
                if tname in call_targets:
                    callers = ", ".join(sorted(set(call_targets[tname])))
                    out_lines.append(f"\n; === ENTRY {tname} | callers: {callers} ===")
            out_lines.append(l)
        (out_dir / f"autoload_{idx}.asm").write_text("\n".join(out_lines) + "\n")

    # 4. Write summary.json and human-readable summary.md
    summary = {
        "stock_rom": str(args.stock_rom),
        "hack_rom": str(args.hack_rom),
        "autoloads": al_summary,
        "arm9_modified_symbols": len(arm9_hook_entries),
        "arm9_items": arm9_hook_entries,
        "modified_overlays_count": len(ov_summary),
        "overlays": ov_summary,
        "entry_point_callers": {k: sorted(set(v)) for k, v in sorted(call_targets.items())},
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    md = ["# Boundless Black 2 + Cascade Analysis Summary\n\n"]
    md.append("## Autoloads\n\n| Idx | Addr | Size | BSS | Push-LR fns |\n|---|---|---|---|---|\n")
    for al in al_summary:
        p = al.get("scan", {}).get("push_lr_count", "-")
        md.append(f"| AL[{al['index']}] | `{al['addr']}..{al['end']}` | {al['size']} | {al['bss']} | {p} |\n")
    md.append(f"\n## ARM9 + Stock Autoloads Modified Symbols ({len(arm9_hook_entries)})\n\n")
    by_src: dict[str, list[dict]] = defaultdict(list)
    for it in arm9_hook_entries:
        by_src[it["source_file"] or "(unmapped)"].append(it)
    for src, its in sorted(by_src.items()):
        md.append(f"### `{src}` ({len(its)})\n")
        for it in its:
            tgts = f" -> {', '.join(it['targets'])}" if it["targets"] else ""
            md.append(f"- `{it['name']}` (`{it['addr']}`, {it['kind']}, {it['diff_bytes']}B){tgts}\n")
    md.append(f"\n## Modified Overlays ({len(ov_summary)})\n\n| Overlay | Modified Symbols | Diff Bytes |\n|---|---|---|\n")
    for ov_name, info in sorted(ov_summary.items(), key=lambda kv: -kv[1]["modified_symbols"]):
        md.append(f"| `{ov_name}` | {info['modified_symbols']} | {info['total_diff_bytes']} |\n")
    (out_dir / "summary.md").write_text("".join(md))

    print(f"Done! Wrote analysis to {out_dir}", flush=True)
    print(f"  ARM9/stock-AL hooks: {len(arm9_hook_entries)}", flush=True)
    print(f"  Modified overlays:   {len(ov_summary)} ({sum(v['modified_symbols'] for v in ov_summary.values())} symbols)", flush=True)
    print(f"  Autoload entrypts:   {len(call_targets)}", flush=True)


if __name__ == "__main__":
    main()
