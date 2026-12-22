"""Black 2 / White 2 ROMs: which game a ROM is, and files of its NitroFS and
members of its Nitro archives (NARC), plus direct .pak + manifest.json reads.
Standard library only."""
import json
import struct
from pathlib import Path

# (game code in the ROM header at 0x0C, without the region letter)
GAMES = {b"IRE": "black2", b"IRD": "white2"}
PAK_HEADER = struct.Struct("<8sI32s20sI")
PAK_ENTRY = struct.Struct("<III")
PAK_MAGIC = b"BW2PAK\0\0"
PAK_VERSIONS = (1, 2)  # v2 only reorders the payloads; the header and index are the same


def game(rom):
    """'black2' or 'white2' from the ROM's header, or None."""
    return GAMES.get(bytes(rom[0x0C:0x0F]))


def file_span(rom_stream, path):
    """Return (offset, size) of NitroFS `path` inside an open binary NDS ROM stream."""
    rom_stream.seek(0x40)
    fnt_off, fnt_size, fat_off, _ = struct.unpack("<IIII", rom_stream.read(16))
    rom_stream.seek(fnt_off)
    fnt = rom_stream.read(fnt_size)

    def lookup(dir_id, name):
        sub_off, first_id = struct.unpack_from("<IH", fnt, (dir_id & 0xFFF) * 8)
        p, fid = sub_off, first_id
        while True:
            t = fnt[p]
            p += 1
            if t == 0:
                return None
            n = t & 0x7F
            nm = bytes(fnt[p:p + n]).decode("latin1")
            p += n
            if t & 0x80:
                sub = struct.unpack_from("<H", fnt, p)[0]
                p += 2
                if nm == name:
                    return "dir", sub
            else:
                if nm == name:
                    return "file", fid
                fid += 1

    cur = 0xF000
    parts = path.split("/")
    for k, part in enumerate(parts):
        found = lookup(cur, part)
        if found is None:
            raise ValueError(f"{path} isn't in this ROM")
        kind, value = found
        if k == len(parts) - 1:
            if kind != "file":
                raise ValueError(f"{path} is a folder")
            rom_stream.seek(fat_off + value * 8)
            start, end = struct.unpack("<II", rom_stream.read(8))
            return start, end - start
        cur = value


def file(rom, path):
    """The bytes of the NitroFS file at path (like 'a/1/5/8')."""
    fnt_off, fnt_size, fat_off, _ = struct.unpack_from("<IIII", rom, 0x40)
    fnt = rom[fnt_off:fnt_off + fnt_size]

    def lookup(dir_id, name):
        sub_off, first_id = struct.unpack_from("<IH", fnt, (dir_id & 0xFFF) * 8)
        p, fid = sub_off, first_id
        while True:
            t = fnt[p]
            p += 1
            if t == 0:
                return None
            n = t & 0x7F
            nm = bytes(fnt[p:p + n]).decode("latin1")
            p += n
            if t & 0x80:
                sub = struct.unpack_from("<H", fnt, p)[0]
                p += 2
                if nm == name:
                    return "dir", sub
            else:
                if nm == name:
                    return "file", fid
                fid += 1

    cur = 0xF000
    parts = path.split("/")
    for k, part in enumerate(parts):
        found = lookup(cur, part)
        if found is None:
            raise ValueError(f"{path} isn't in this ROM")
        kind, value = found
        if k == len(parts) - 1:
            if kind != "file":
                raise ValueError(f"{path} is a folder")
            start, end = struct.unpack_from("<II", rom, fat_off + value * 8)
            return bytes(rom[start:end])
        cur = value


def narc_member(narc, index):
    """Member index of a NARC archive."""
    if narc[:4] != b"NARC":
        raise ValueError("not a NARC archive")
    p = struct.unpack_from("<H", narc, 0xC)[0]
    btaf_size, count = struct.unpack_from("<IH", narc, p + 4)
    if index >= count:
        raise ValueError(f"the archive has {count} members, not {index + 1}")
    start, end = struct.unpack_from("<II", narc, p + 12 + index * 8)
    p += btaf_size
    p += struct.unpack_from("<I", narc, p + 4)[0]          # BTNF
    base = p + 8                                           # GMIF's data
    return narc[base + start:base + end]


def file_span_from_pak(pak_path, manifest_path, path):
    """Return (detected_game, offset, size) of NitroFS `path` inside a BW2PAK pack."""
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    target_id = None
    target_size = None
    for item in manifest.get("files", []):
        if item.get("path") == path:
            target_id = item.get("id")
            target_size = item.get("size")
            break
    if target_id is None:
        raise ValueError(f"{path} isn't in {manifest_path}")
    with Path(pak_path).open("rb") as stream:
        raw_hdr = stream.read(PAK_HEADER.size)
        if len(raw_hdr) != PAK_HEADER.size:
            raise ValueError("truncated .pak header")
        magic, version, build_raw, _rom_sha1, count = PAK_HEADER.unpack(raw_hdr)
        if magic != PAK_MAGIC or version not in PAK_VERSIONS:
            raise ValueError("unsupported .pak format/version")
        build_id = build_raw.rstrip(b"\0").decode("utf-8", errors="replace")
        detected_game = "white2" if build_id.startswith("white2-") else (
            "black2" if build_id.startswith("black2-") else None
        )
        index_bytes = stream.read(count * PAK_ENTRY.size)
        if len(index_bytes) != count * PAK_ENTRY.size:
            raise ValueError("truncated .pak index")
        for idx in range(count):
            fid, offset, size = PAK_ENTRY.unpack_from(index_bytes, idx * PAK_ENTRY.size)
            if fid == target_id:
                if size != target_size:
                    raise ValueError(f"size mismatch for {path} in .pak")
                return detected_game, offset, size
    raise ValueError(f"file ID {target_id} ({path}) missing from .pak index")


def file_from_pak(pak_path, manifest_path, path):
    """Read (game_id_or_None, file_bytes) for NitroFS `path` from a BW2PAK pack."""
    detected_game, offset, size = file_span_from_pak(pak_path, manifest_path, path)
    with Path(pak_path).open("rb") as stream:
        stream.seek(offset)
        data = stream.read(size)
        if len(data) != size:
            raise ValueError(f"truncated data for {path} in .pak")
        return detected_game, data
