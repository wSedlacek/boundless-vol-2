#!/usr/bin/env python3
"""Map, stage, collision, entity, path-validation, and live visual backdrop tool for storytelling.

Gives the Director subagent (and the main-thread stage manager) exact spatial,
mechanical, and visual ground truth for any zone in BW1, BW2, or Unwritten Johto:

  - `zones`:      search/list zones across BW1 and BB2/Johto with exact header IDs
  - `map`:        render annotated ASCII stage map + walkable bounds + NPCs/warps/triggers/BGs + heights
  - `check-path`: simulate a Gen 5 movement sequence against real sec1 collision, NPCs, triggers, and widescreen viewport
  - `snapshot`:   capture a live hidden-Azahar 3DS widescreen backdrop PNG at exact (zone, x, z, y, dir)
  - `clip`:       capture a live hidden-Azahar 3DS widescreen MP4 video clip (+ contact sheet) of any scene

Clean-room: reads local ROMs discovered via `tools.workspace` at runtime; commits zero ROM binaries.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.story_scripts import parse_entity_table  # noqa: E402
from tools.workspace import find_boundless_black2, find_vanilla_black1  # noqa: E402

ZONE_RECORD_SIZE = 48
CHUNK_TILES = 32
SEC1_TILE_SIZE = 8
SEC1_HEADER_SIZE = 4
SEC1_MIN_SIZE = SEC1_HEADER_SIZE + CHUNK_TILES * CHUNK_TILES * SEC1_TILE_SIZE

UNWRITTEN_BW1_ZONE_BASE = 1280

# New 3DS widescreen viewport (400x240): visible tiles from camera center before an actor is fully off-screen.
WIDESCREEN_CLEAR_X = 9
WIDESCREEN_CLEAR_Z = 6

DIR_NAMES = {0: "UP", 1: "DOWN", 2: "LEFT", 3: "RIGHT"}
DIR_DELTAS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
    "NORTH": (0, -1),
    "SOUTH": (0, 1),
    "WEST": (-1, 0),
    "EAST": (1, 0),
}


@dataclass(frozen=True)
class ZoneInfo:
    era: str
    zone_id: int
    unwritten_zone_id: int
    name: str
    map_type: int
    matrix_id: int
    script_id: int
    init_script_id: int
    text_bank_id: int
    entity_id: int
    parent_zone_id: int
    fly_x: int
    fly_z: int


@dataclass(frozen=True)
class TileInfo:
    x: int
    z: int
    blocked: bool
    terrain: int
    flags: int
    height_raw: int
    slope_raw: int

    @property
    def is_water(self) -> bool:
        return self.terrain in (0x10, 0x11, 0x12, 0x15, 0x16, 0x17)

    @property
    def is_slope_or_stairs(self) -> bool:
        return self.slope_raw != 0 or self.terrain in (0x30, 0x31, 0x32, 0x33)


@dataclass(frozen=True)
class NpcEntity:
    uid: int
    obj_id: int
    move_code: int
    event_type: int
    flag: int
    scr_id: int
    direction: int
    is_rail: bool
    x: int
    z: int
    y_fx: int


@dataclass(frozen=True)
class WarpEntity:
    index: int
    dest_zone: int
    dest_warp: int
    direction: int
    x: int
    z: int
    width: int
    height: int


@dataclass(frozen=True)
class TriggerEntity:
    index: int
    scr_id: int
    var_id: int
    var_val: int
    x: int
    z: int
    width: int
    height: int


@dataclass(frozen=True)
class BgEntity:
    index: int
    scr_id: int
    kind: int
    x: int
    z: int


def parse_matrix_blob(raw_matrix: bytes) -> tuple[int, int, list[int], list[int]]:
    """Parse a Gen 5 `a/0/0/9` matrix file into `(w, h, chunk_ids, header_ids)`."""
    if len(raw_matrix) < 8:
        raise ValueError(f"Matrix blob too short ({len(raw_matrix)} bytes)")
    has_headers = struct.unpack_from("<I", raw_matrix, 0)[0]
    w, h = struct.unpack_from("<HH", raw_matrix, 4)
    ncell = w * h
    cids = list(struct.unpack_from(f"<{ncell}I", raw_matrix, 8))
    hdrs = (
        list(struct.unpack_from(f"<{ncell}I", raw_matrix, 8 + 4 * ncell))
        if has_headers and len(raw_matrix) >= 8 + 8 * ncell
        else [0] * ncell
    )
    return w, h, cids, hdrs


def extract_sec1_from_chunk(chunk: bytes) -> bytes | None:
    """Extract the 32x32 `sec1` terrain/collision grid from a Gen 5 `a/0/0/8` map chunk."""
    if len(chunk) < 20:
        return None
    magic = chunk[:2]
    if magic in (b"WB", b"NG", b"GC", b"RD"):  # GC stacks a second floor after this one
        sec_count = struct.unpack_from("<H", chunk, 2)[0]
        if sec_count >= 2 and len(chunk) >= 12:
            o_ter = struct.unpack_from("<I", chunk, 8)[0]
            if o_ter + SEC1_MIN_SIZE <= len(chunk):
                w, h = struct.unpack_from("<HH", chunk, o_ter)
                if w == CHUNK_TILES and h == CHUNK_TILES:
                    return chunk[o_ter : o_ter + SEC1_MIN_SIZE]
    # Fallback scan for 32x32 header in non-standard chunk headers
    for off in range(0, min(len(chunk) - SEC1_MIN_SIZE, 0x40), 2):
        w, h = struct.unpack_from("<HH", chunk, off)
        if w == CHUNK_TILES and h == CHUNK_TILES:
            return chunk[off : off + SEC1_MIN_SIZE]
    return None


def decode_sec1_tile(sec1: bytes, lx: int, lz: int, wx: int, wz: int) -> TileInfo:
    """Decode one 8-byte tile record from a Gen 5 32x32 `sec1` section."""
    off = SEC1_HEADER_SIZE + (lz * CHUNK_TILES + lx) * SEC1_TILE_SIZE
    slope_raw, height_raw, terrain, flags = struct.unpack_from("<hhHH", sec1, off)
    blocked = bool(flags & 0x0001)
    return TileInfo(
        x=wx,
        z=wz,
        blocked=blocked,
        terrain=terrain & 0xFF,
        flags=flags,
        height_raw=height_raw,
        slope_raw=slope_raw,
    )


def parse_zone_entities(ent_blob: bytes) -> dict[str, list[Any]]:
    """Decode an `a/1/2/6` (BW2) or `a/1/2/5` (BW1) entity table into typed records."""
    parsed = parse_entity_table(ent_blob)
    npcs: list[NpcEntity] = []
    for rec in parsed["npcs"]:
        uid, obj, mv, et, flag, scr, d, _p0, _p1, _p2, _aw, _ah, rail, x, z, y_fx = struct.unpack(
            "<12HIHHi", rec
        )
        npcs.append(
            NpcEntity(
                uid=uid,
                obj_id=obj,
                move_code=mv,
                event_type=et,
                flag=flag,
                scr_id=scr,
                direction=d,
                is_rail=bool(rail),
                x=x,
                z=z,
                y_fx=y_fx,
            )
        )

    warps: list[WarpEntity] = []
    for idx, rec in enumerate(parsed["warps"]):
        dest_zone, dest_warp, _dir_byte, _unk, is_rail = struct.unpack_from("<HHBBH", rec, 0)
        wx_raw, _wy, wz_raw, ww, wh = struct.unpack_from("<HHHHH", rec, 8)
        wx = wx_raw // 16 if not is_rail else wx_raw
        wz = wz_raw // 16 if not is_rail else wz_raw
        warps.append(
            WarpEntity(
                index=idx,
                dest_zone=dest_zone,
                dest_warp=dest_warp,
                direction=_dir_byte,
                x=wx,
                z=wz,
                width=max(1, ww),
                height=max(1, wh),
            )
        )

    triggers: list[TriggerEntity] = []
    for idx, rec in enumerate(parsed["triggers"]):
        scr_id, var_val, var_id, _unk1, _unk2, tx, tz, tw, th, _wy = struct.unpack_from("<5H4hh", rec, 0)
        triggers.append(
            TriggerEntity(
                index=idx,
                scr_id=scr_id,
                var_id=var_id,
                var_val=var_val,
                x=tx,
                z=tz,
                width=max(1, tw),
                height=max(1, th),
            )
        )

    bgs: list[BgEntity] = []
    for idx, rec in enumerate(parsed["bgs"]):
        scr_id, kind, _dir, _unk = struct.unpack_from("<4H", rec, 0)
        bx, bz, _by = struct.unpack_from("<iii", rec, 8)
        bgs.append(BgEntity(index=idx, scr_id=scr_id, kind=kind, x=bx, z=bz))

    return {"npcs": npcs, "warps": warps, "triggers": triggers, "bgs": bgs}


def parse_move_spec(spec: str) -> list[tuple[str, int]]:
    """Parse a move specification string like `'DOWN:3,LEFT:1'` into `(DIR, steps)` pairs."""
    out: list[tuple[str, int]] = []
    for raw_part in spec.split(","):
        part = raw_part.strip()
        if not part:
            continue
        if ":" in part:
            d_str, cnt_str = part.split(":", 1)
            cnt = int(cnt_str.strip())
        else:
            d_str, cnt = part, 1
        d_norm = d_str.strip().upper()
        if d_norm not in DIR_DELTAS:
            raise ValueError(f"Unknown direction {d_str!r}; expected one of {sorted(DIR_DELTAS)}")
        if cnt < 0:
            raise ValueError(f"Negative step count in {part!r}")
        out.append((d_norm, cnt))
    return out


def simulate_path(
    tiles: dict[tuple[int, int], TileInfo],
    start: tuple[int, int],
    moves: Sequence[tuple[str, int]],
    *,
    occupied: dict[tuple[int, int], str] | None = None,
    triggers: Sequence[TriggerEntity] = (),
    camera_center: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Simulate a Gen 5 actor path against a tile grid, occupied actor coordinates, and triggers."""
    occupied = dict(occupied or {})
    cx, cz = start
    steps_log: list[dict[str, Any]] = []
    errors: list[str] = []
    warnings: list[str] = []

    def _tile_triggers(x: int, z: int) -> list[TriggerEntity]:
        return [
            t
            for t in triggers
            if t.x <= x < t.x + t.width and t.z <= z < t.z + t.height
        ]

    start_tile = tiles.get((cx, cz))
    if start_tile is None:
        warnings.append(f"Start tile ({cx}, {cz}) is outside loaded map chunks")
    elif start_tile.blocked:
        errors.append(f"Start tile ({cx}, {cz}) is BLOCKED (flags=0x{start_tile.flags:04X})")

    for direction, count in moves:
        dx, dz = DIR_DELTAS[direction]
        for _ in range(count):
            nx, nz = cx + dx, cz + dz
            t = tiles.get((nx, nz))
            entry: dict[str, Any] = {"x": nx, "z": nz, "dir": direction}
            if t is None:
                entry["status"] = "out_of_bounds"
                warnings.append(f"Step to ({nx}, {nz}) leaves loaded map chunk")
            else:
                entry["blocked"] = t.blocked
                entry["terrain"] = f"0x{t.terrain:02X}"
                entry["slope"] = t.slope_raw
                entry["height"] = t.height_raw
                if t.blocked:
                    errors.append(
                        f"Blocked collision at ({nx}, {nz}) moving {direction} "
                        f"(terrain=0x{t.terrain:02X}, flags=0x{t.flags:04X})"
                    )
                if t.is_water:
                    warnings.append(f"Step onto water tile at ({nx}, {nz})")
            if (nx, nz) in occupied:
                errors.append(f"Actor collision at ({nx}, {nz}) with {occupied[(nx, nz)]}")
                entry["actor_hit"] = occupied[(nx, nz)]
            trig_hits = _tile_triggers(nx, nz)
            if trig_hits:
                warnings.append(
                    f"Step onto trigger tile ({nx}, {nz}): "
                    + ", ".join(f"TRIG[{tr.index}] scr={tr.scr_id} var=0x{tr.var_id:04X}=={tr.var_val}" for tr in trig_hits)
                )
                entry["triggers"] = [tr.index for tr in trig_hits]
            steps_log.append(entry)
            cx, cz = nx, nz

    cam = camera_center or start
    dx_cam = abs(cx - cam[0])
    dz_cam = abs(cz - cam[1])
    clears_widescreen = dx_cam >= WIDESCREEN_CLEAR_X or dz_cam >= WIDESCREEN_CLEAR_Z

    return {
        "ok": len(errors) == 0,
        "start": list(start),
        "end": [cx, cz],
        "total_steps": len(steps_log),
        "errors": errors,
        "warnings": warnings,
        "camera_center": list(cam),
        "delta_from_camera": [cx - cam[0], cz - cam[1]],
        "clears_3ds_widescreen": clears_widescreen,
        "steps": steps_log,
    }


def render_ascii_stage(
    tiles: dict[tuple[int, int], TileInfo],
    entities: dict[str, list[Any]],
    *,
    x_min: int,
    x_max: int,
    z_min: int,
    z_max: int,
    extra_actors: dict[tuple[int, int], str] | None = None,
) -> tuple[str, list[str]]:
    """Render an annotated ASCII stage grid for the Director subagent."""
    extra_actors = dict(extra_actors or {})
    npc_pos: dict[tuple[int, int], list[NpcEntity]] = {}
    for npc in entities.get("npcs", []):
        if not npc.is_rail:
            npc_pos.setdefault((npc.x, npc.z), []).append(npc)

    warp_pos = {(w.x, w.z) for w in entities.get("warps", [])}
    bg_pos = {(b.x, b.z) for b in entities.get("bgs", [])}
    trig_pos: set[tuple[int, int]] = set()
    for tr in entities.get("triggers", []):
        for tx in range(tr.x, tr.x + tr.width):
            for tz in range(tr.z, tr.z + tr.height):
                trig_pos.add((tx, tz))

    header_xs = "      " + " ".join(f"{x % 100:02d}" for x in range(x_min, x_max + 1))
    lines = [header_xs]
    legend_notes: list[str] = [
        "Legend: .. walkable | ## blocked | ~~ water | == stairs/slope | WW warp | BB sign/shrine/BG | TT trigger | @X extra actor | n# existing NPC"
    ]

    for z in range(z_min, z_max + 1):
        cells: list[str] = []
        for x in range(x_min, x_max + 1):
            if (x, z) in extra_actors:
                tag = extra_actors[(x, z)][:2].ljust(2, ".")
                cells.append(tag)
                continue
            if (x, z) in npc_pos:
                uid = npc_pos[(x, z)][0].uid
                cells.append(f"n{uid % 10}" if uid < 10 else f"N{uid % 10}")
                continue
            if (x, z) in warp_pos:
                cells.append("WW")
                continue
            if (x, z) in bg_pos:
                cells.append("BB")
                continue
            t = tiles.get((x, z))
            if t is None:
                cells.append("  ")
            elif t.blocked:
                cells.append("##")
            elif (x, z) in trig_pos:
                cells.append("TT")
            elif t.is_water:
                cells.append("~~")
            elif t.is_slope_or_stairs:
                cells.append("==")
            else:
                cells.append("..")
        lines.append(f"{z:4d}: " + " ".join(cells))

    return "\n".join(lines), legend_notes


class RomStageLoader:
    """Lazy ROM reader for BW1 and BB2/Johto zone headers, entities, and `sec1` map grids."""

    def __init__(self, *, era: str = "bw2", rom_path: Path | None = None) -> None:
        import ndspy.narc  # type: ignore[import-untyped]
        import ndspy.rom  # type: ignore[import-untyped]

        self._narc_mod = ndspy.narc
        self.era = era
        if rom_path is None:
            rom_path = find_vanilla_black1() if era == "bw1" else find_boundless_black2()
        if rom_path is None or not rom_path.is_file():
            raise FileNotFoundError(
                f"Could not find {'BW1' if era == 'bw1' else 'Boundless Black 2'} ROM via tools.workspace"
            )
        self.rom_path = rom_path
        self.rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
        self._ztable = ndspy.narc.NARC(self.rom.getFileByName("a/0/1/2")).files[0]
        self._matrices = ndspy.narc.NARC(self.rom.getFileByName("a/0/0/9"))
        self._maps = ndspy.narc.NARC(self.rom.getFileByName("a/0/0/8"))
        ent_path = "a/1/2/5" if era == "bw1" else "a/1/2/6"
        self._entities = ndspy.narc.NARC(self.rom.getFileByName(ent_path))
        self._place_names = self._load_place_names()

    def _load_place_names(self) -> list[str]:
        try:
            from research.scripts.ingest_nds_roms import decode_gen5_text

            sys_txt = self._narc_mod.NARC(self.rom.getFileByName("a/0/0/2"))
            bank_id = 89 if self.era == "bw1" else 109
            return decode_gen5_text(sys_txt.files[bank_id])
        except Exception:
            return []

    def zone_count(self) -> int:
        return len(self._ztable) // ZONE_RECORD_SIZE

    def get_zone(self, raw_zone_id: int) -> ZoneInfo:
        if not (0 <= raw_zone_id < self.zone_count()):
            raise ValueError(f"{self.era} zone {raw_zone_id} out of range (0..{self.zone_count() - 1})")
        rec = self._ztable[raw_zone_id * ZONE_RECORD_SIZE : (raw_zone_id + 1) * ZONE_RECORD_SIZE]
        u16s = struct.unpack_from("<24H", rec, 0)
        name_id = u16s[13] & 0x3FF
        name = self._place_names[name_id] if 0 <= name_id < len(self._place_names) else f"Zone {raw_zone_id}"
        unwritten_id = raw_zone_id + UNWRITTEN_BW1_ZONE_BASE if self.era == "bw1" else raw_zone_id
        return ZoneInfo(
            era=self.era,
            zone_id=raw_zone_id,
            unwritten_zone_id=unwritten_id,
            name=name,
            map_type=rec[0],
            matrix_id=u16s[2],
            script_id=u16s[3],
            init_script_id=u16s[4],
            text_bank_id=u16s[5],
            entity_id=u16s[11],
            parent_zone_id=u16s[12],
            fly_x=u16s[18],
            fly_z=u16s[22],
        )

    def get_entities(self, zone: ZoneInfo) -> dict[str, list[Any]]:
        if zone.entity_id >= len(self._entities.files):
            return {"npcs": [], "warps": [], "triggers": [], "bgs": []}
        return parse_zone_entities(self._entities.files[zone.entity_id])

    def get_text_bank(self, bank_id: int) -> list[str]:
        """Decode all strings in `a/0/0/3[bank_id]` from this ROM."""
        from research.scripts.ingest_nds_roms import decode_gen5_text

        narc = self._narc_mod.NARC(self.rom.getFileByName("a/0/0/3"))
        if not (0 <= bank_id < len(narc.files)):
            return []
        return decode_gen5_text(narc.files[bank_id])

    def get_script_bytes(self, script_id: int) -> bytes:
        """Return raw field script bytes from `a/0/5/7` (BW1) or `a/0/5/6` (BW2)."""
        path = "a/0/5/7" if self.era == "bw1" else "a/0/5/6"
        narc = self._narc_mod.NARC(self.rom.getFileByName(path))
        if not (0 <= script_id < len(narc.files)):
            return b""
        return bytes(narc.files[script_id])

    def load_tiles_window(
        self,
        zone: ZoneInfo,
        x_min: int,
        x_max: int,
        z_min: int,
        z_max: int,
    ) -> dict[tuple[int, int], TileInfo]:
        if zone.matrix_id >= len(self._matrices.files):
            return {}
        w, h, cids, _hdrs = parse_matrix_blob(self._matrices.files[zone.matrix_id])
        sec1_cache: dict[tuple[int, int], bytes | None] = {}
        tiles: dict[tuple[int, int], TileInfo] = {}
        for z in range(z_min, z_max + 1):
            cz = z // CHUNK_TILES
            lz = z % CHUNK_TILES
            if not (0 <= cz < h):
                continue
            for x in range(x_min, x_max + 1):
                cx = x // CHUNK_TILES
                lx = x % CHUNK_TILES
                if not (0 <= cx < w):
                    continue
                key = (cx, cz)
                if key not in sec1_cache:
                    cid = cids[cz * w + cx]
                    if cid == 0xFFFFFFFF or cid >= len(self._maps.files):
                        sec1_cache[key] = None
                    else:
                        sec1_cache[key] = extract_sec1_from_chunk(self._maps.files[cid])
                sec1 = sec1_cache[key]
                if sec1 is not None:
                    tiles[(x, z)] = decode_sec1_tile(sec1, lx, lz, x, z)
        return tiles


def _resolve_era_and_zone(zone_id: int, era_arg: str) -> tuple[str, int]:
    if era_arg == "bw1":
        raw = zone_id - UNWRITTEN_BW1_ZONE_BASE if zone_id >= UNWRITTEN_BW1_ZONE_BASE else zone_id
        return "bw1", raw
    if era_arg == "bw2":
        return "bw2", zone_id
    # auto
    if zone_id >= UNWRITTEN_BW1_ZONE_BASE:
        return "bw1", zone_id - UNWRITTEN_BW1_ZONE_BASE
    return "bw2", zone_id


def _auto_window(
    zone: ZoneInfo,
    entities: dict[str, list[Any]],
    cx: int | None,
    cz: int | None,
    radius: int,
) -> tuple[int, int, int, int]:
    if cx is not None and cz is not None:
        return max(0, cx - radius), cx + radius, max(0, cz - radius), cz + radius
    xs: list[int] = []
    zs: list[int] = []
    for npc in entities["npcs"]:
        if not npc.is_rail and (npc.x > 0 or npc.z > 0):
            xs.append(npc.x)
            zs.append(npc.z)
    for w in entities["warps"]:
        if w.x > 0 or w.z > 0:
            xs.append(w.x)
            zs.append(w.z)
    for b in entities["bgs"]:
        if b.x > 0 or b.z > 0:
            xs.append(b.x)
            zs.append(b.z)
    if xs and zs:
        x_lo, x_hi = min(xs), max(xs)
        z_lo, z_hi = min(zs), max(zs)
        if (x_hi - x_lo) <= 40 and (z_hi - z_lo) <= 40:
            return max(0, x_lo - 3), x_hi + 3, max(0, z_lo - 3), z_hi + 3
        mid_x = (x_lo + x_hi) // 2
        mid_z = (z_lo + z_hi) // 2
        return max(0, mid_x - radius), mid_x + radius, max(0, mid_z - radius), mid_z + radius
    fx, fz = zone.fly_x, zone.fly_z
    return max(0, fx - radius), fx + radius, max(0, fz - radius), fz + radius


def _parse_extra_actors(raw: str | None) -> dict[tuple[int, int], str]:
    out: dict[tuple[int, int], str] = {}
    if not raw:
        return out
    for item in raw.split(","):
        item = item.strip()
        if not item or "@" not in item:
            continue
        label, coords = item.rsplit("@", 1)
        x_s, z_s = coords.split(":", 1) if ":" in coords else coords.split("/", 1)
        out[(int(x_s), int(z_s))] = label.strip()
    return out


def cmd_zones(args: argparse.Namespace) -> int:
    eras = ("bw1", "bw2") if args.era == "all" else (args.era,)
    query = (args.search or "").lower()
    rows: list[dict[str, Any]] = []
    for era in eras:
        loader = RomStageLoader(era=era)
        for zid in range(loader.zone_count()):
            z = loader.get_zone(zid)
            if query and query not in z.name.lower() and query != str(z.zone_id) and query != str(z.unwritten_zone_id):
                continue
            rows.append(asdict(z))
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    for r in rows[: args.limit]:
        print(
            f"[{r['era']}] z={r['zone_id']:4d} (v3={r['unwritten_zone_id']:4d})  "
            f"mat={r['matrix_id']:3d} scr={r['script_id']:4d} txt={r['text_bank_id']:4d} "
            f"ent={r['entity_id']:4d} fly=({r['fly_x']},{r['fly_z']})  {r['name']}"
        )
    if len(rows) > args.limit:
        print(f"... ({len(rows) - args.limit} more; pass --limit to show more)")
    return 0


def cmd_map(args: argparse.Namespace) -> int:
    era, raw_zid = _resolve_era_and_zone(args.zone_id, args.era)
    loader = RomStageLoader(era=era)
    zone = loader.get_zone(raw_zid)
    entities = loader.get_entities(zone)
    x_min, x_max, z_min, z_max = _auto_window(zone, entities, args.cx, args.cz, args.radius)
    tiles = loader.load_tiles_window(zone, x_min, x_max, z_min, z_max)
    extra = _parse_extra_actors(args.actors)

    walkable_coords = [(t.x, t.z) for t in tiles.values() if not t.blocked]
    heights = sorted({t.height_raw for t in tiles.values() if not t.blocked})
    rail_npcs = [n for n in entities["npcs"] if n.is_rail]

    ascii_map, legend = render_ascii_stage(
        tiles,
        entities,
        x_min=x_min,
        x_max=x_max,
        z_min=z_min,
        z_max=z_max,
        extra_actors=extra,
    )

    payload = {
        "zone": asdict(zone),
        "window": {"x_min": x_min, "x_max": x_max, "z_min": z_min, "z_max": z_max},
        "is_rail_zone": len(rail_npcs) > 0 and len(walkable_coords) == 0,
        "walkable_tile_count": len(walkable_coords),
        "distinct_walkable_heights": heights,
        "widescreen_clear_tiles": {"x": WIDESCREEN_CLEAR_X, "z": WIDESCREEN_CLEAR_Z},
        "npcs": [asdict(n) for n in entities["npcs"]],
        "warps": [asdict(w) for w in entities["warps"]],
        "triggers": [asdict(t) for t in entities["triggers"]],
        "bgs": [asdict(b) for b in entities["bgs"]],
        "ascii_map": ascii_map,
    }

    if args.json:
        print(json.dumps(payload, indent=2))
        return 0

    print(
        f"=== STAGE MAP: {zone.name} ({zone.era} z={zone.zone_id}, unwritten={zone.unwritten_zone_id}) ===\n"
        f"matrix={zone.matrix_id} scr={zone.script_id} init={zone.init_script_id} "
        f"txt={zone.text_bank_id} ent={zone.entity_id} fly=({zone.fly_x},{zone.fly_z}) "
        f"walkable_in_window={len(walkable_coords)} heights={heights}"
    )
    if payload["is_rail_zone"]:
        print("NOTE: Rail-based zone (uses rail coordinates rather than flat grid sec1).")
    print()
    print(ascii_map)
    print()
    for note in legend:
        print(note)
    print("\n-- NPCs --")
    for n in entities["npcs"]:
        if n.is_rail or (x_min - 4 <= n.x <= x_max + 4 and z_min - 4 <= n.z <= z_max + 4):
            d_str = DIR_NAMES.get(n.direction, str(n.direction))
            print(
                f"  NPC uid={n.uid:2d} obj={n.obj_id:4d} pos=({n.x},{n.z}) y_fx={n.y_fx} "
                f"dir={d_str:5s} flag=0x{n.flag:04X} scr={n.scr_id:4d} rail={int(n.is_rail)}"
            )
    print("-- Warps --")
    for w in entities["warps"]:
        print(
            f"  WARP[{w.index}] pos=({w.x},{w.z}) {w.width}x{w.height} -> dest_zone={w.dest_zone} warp={w.dest_warp}"
        )
    print("-- Triggers --")
    for t in entities["triggers"]:
        print(
            f"  TRIG[{t.index}] pos=({t.x},{t.z}) {t.width}x{t.height} scr={t.scr_id} var=0x{t.var_id:04X}=={t.var_val}"
        )
    print("-- BG Events (Signs / Shrines / Landmarks) --")
    for b in entities["bgs"]:
        print(f"  BG[{b.index}] pos=({b.x},{b.z}) scr={b.scr_id} kind={b.kind}")
    return 0


def cmd_check_path(args: argparse.Namespace) -> int:
    era, raw_zid = _resolve_era_and_zone(args.zone_id, args.era)
    sx, sz = (int(v.strip()) for v in args.start.split(",", 1))
    moves = parse_move_spec(args.moves)
    cam = (
        tuple(int(v.strip()) for v in args.camera_center.split(",", 1))
        if args.camera_center
        else (sx, sz)
    )
    loader = RomStageLoader(era=era)
    zone = loader.get_zone(raw_zid)
    entities = loader.get_entities(zone)
    pad = sum(cnt for _, cnt in moves) + 6
    tiles = loader.load_tiles_window(zone, max(0, sx - pad), sx + pad, max(0, sz - pad), sz + pad)

    occupied = _parse_extra_actors(args.actors)
    if not args.ignore_existing_npcs:
        for npc in entities["npcs"]:
            if not npc.is_rail and (npc.x, npc.z) != (sx, sz) and npc.flag == 0:
                occupied.setdefault((npc.x, npc.z), f"NPC(uid={npc.uid},obj={npc.obj_id})")

    res = simulate_path(
        tiles,
        (sx, sz),
        moves,
        occupied=occupied,
        triggers=entities["triggers"],
        camera_center=(cam[0], cam[1]),
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["ok"] else "FAIL"
        print(
            f"[{status}] {zone.name} ({era} z={raw_zid}): ({sx},{sz}) -> ({res['end'][0]},{res['end'][1]}) "
            f"in {res['total_steps']} steps | clears_3ds_widescreen={res['clears_3ds_widescreen']}"
        )
        for err in res["errors"]:
            print(f"  ERROR: {err}")
        for warn in res["warnings"]:
            print(f"  WARN:  {warn}")
    return 0 if res["ok"] else 1


def scan_script_anchors(script: bytes) -> dict[str, Any]:
    """Scan raw Gen 5 field script bytecode for key structural anchors (entries, trainer battles, msg calls)."""
    from tools.unwritten.field_events import script_entries

    entries = script_entries(script) if script else []
    battles: list[dict[str, Any]] = []
    actor_msgs: list[dict[str, Any]] = []
    # Conservative linear scan of 2-byte aligned positions for exact opcode signatures:
    # - CallTrainerBattle (0x0085): <HHHH (op, tr1, tr2, flags) where tr1 in 1..2500 and flags in 0..3
    # - ActorMsg (0x003C) / ParentActorMsg (0x003D): <6H (op, 0x0400, msg_id, actor, pos, frame)
    n = len(script)
    off = len(entries) * 4 + 2 if entries else 0
    while off + 2 <= n:
        op = struct.unpack_from("<H", script, off)[0]
        if op == 0x0085 and off + 8 <= n:
            _op, tr1, tr2, fl = struct.unpack_from("<HHHH", script, off)
            if 1 <= tr1 <= 2500 and tr2 <= 2500 and fl <= 3:
                battles.append({"offset": f"0x{off:04X}", "trainer_id": tr1, "partner_id": tr2})
        elif op in (0x003C, 0x003D) and off + 12 <= n:
            _op, mfile, msg_id, actor, pos, frame = struct.unpack_from("<6H", script, off)
            if mfile == 0x0400 and msg_id < 500 and pos <= 10 and frame <= 10:
                actor_msgs.append(
                    {
                        "offset": f"0x{off:04X}",
                        "kind": "actor_msg" if op == 0x003C else "parent_actor_msg",
                        "msg_id": msg_id,
                        "actor": actor,
                    }
                )
        off += 1
    return {
        "script_bytes": n,
        "entry_count": len(entries),
        "trainer_battles": battles,
        "actor_messages": actor_msgs,
    }


def cmd_existing_script(args: argparse.Namespace) -> int:
    """Inspect a zone's existing canonical text bank and script anchors before modifying it."""
    era, raw_zid = _resolve_era_and_zone(args.zone_id, args.era)
    loader = RomStageLoader(era=era)
    zone = loader.get_zone(raw_zid)
    lines = loader.get_text_bank(zone.text_bank_id)
    raw_scr = loader.get_script_bytes(zone.script_id)
    anchors = scan_script_anchors(raw_scr)

    query = (args.search or "").lower()
    filtered_lines: list[dict[str, Any]] = []
    start_id = args.start if args.start is not None else 0
    end_id = args.end if args.end is not None else len(lines) - 1
    for idx, text in enumerate(lines):
        if not (start_id <= idx <= end_id):
            continue
        clean = " ".join(text.split())
        if query and query not in clean.lower():
            continue
        filtered_lines.append({"msg_id": idx, "text": clean})

    payload = {
        "zone": asdict(zone),
        "total_messages": len(lines),
        "messages": filtered_lines,
        "script_anchors": anchors,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(
        f"=== EXISTING SCRIPT & TEXT: {zone.name} ({zone.era} z={zone.zone_id}, unwritten={zone.unwritten_zone_id}) ===\n"
        f"scr={zone.script_id} ({anchors['script_bytes']} bytes, {anchors['entry_count']} entries) | "
        f"txt={zone.text_bank_id} ({len(lines)} messages)"
    )
    if anchors["trainer_battles"]:
        print("\n-- Trainer Battle Anchors (`CallTrainerBattle` 0x0085) --")
        for b in anchors["trainer_battles"]:
            print(f"  {b['offset']}: trainer_id={b['trainer_id']} (partner={b['partner_id']})")
    if anchors["actor_messages"]:
        shown_msgs = [
            m for m in anchors["actor_messages"]
            if start_id <= m["msg_id"] <= end_id
        ][:40]
        if shown_msgs:
            print("\n-- Script Message Call Order (in selected range) --")
            for m in shown_msgs:
                print(f"  {m['offset']}: {m['kind']} msg_id={m['msg_id']} actor={m['actor']}")
    print(f"\n-- Existing Text Bank `a/0/0/3[{zone.text_bank_id}]` ({len(filtered_lines)} shown) --")
    for item in filtered_lines:
        print(f"  [{item['msg_id']:3d}] {item['text']}")
    return 0


def cmd_snapshot(args: argparse.Namespace) -> int:
    """Capture a live hidden-Azahar 3DS widescreen backdrop PNG for visual stage inspection."""
    port_dir = ROOT / "tools" / "port"
    for p in (str(ROOT / "tools"), str(port_dir)):
        if p not in sys.path:
            sys.path.insert(0, p)

    import replay_harness as rh  # noqa: E402
    from tools.unwritten.smoke_unwritten_story import (  # noqa: E402
        BOOT_STEPS,
        UNWRITTEN_ERA_BW1,
        UNWRITTEN_ERA_BW2,
        build_unwritten_story_save,
    )

    era, raw_zid = _resolve_era_and_zone(args.zone_id, args.era)
    unwritten_zid = raw_zid + UNWRITTEN_BW1_ZONE_BASE if era == "bw1" else raw_zid
    active_era = UNWRITTEN_ERA_BW1 if era == "bw1" else UNWRITTEN_ERA_BW2

    out_path = Path(args.out).resolve() if args.out else (
        ROOT / "build" / "replays" / "story_stage" / f"z{unwritten_zid}_{int(args.x)}_{int(args.z)}.png"
    )
    run_dir = out_path.parent / f"_run_{out_path.stem}"
    save_path = run_dir / "stage_snap.sav"

    flags: dict[int, int] = {}
    if args.flags:
        for item in args.flags.split(","):
            if "=" in item:
                k, v = item.split("=", 1)
                flags[int(k.strip(), 0)] = int(v.strip(), 0)

    build_unwritten_story_save(
        save_path,
        zone_id=unwritten_zid,
        tile_x=args.x + 0.5 if args.x == int(args.x) else args.x,
        tile_z=args.z + 0.5 if args.z == int(args.z) else args.z,
        world_y=args.y,
        rotation=args.dir,
        campaign_stage=args.stage,
        active_era=active_era,
        flags=flags or None,
    )

    scenario = {
        "save": str(save_path),
        "target": "unwritten-debug",
        "steps": BOOT_STEPS + [{"wait": 30}, {"shot": "backdrop"}, {"shot_done": True}],
        "crop": "top",
        "sheet": False,
        "timeout": 120,
        "assert": {"no_fatal": True, "min_shots": 1},
    }
    rep = rh.run_script_scenario(
        f"stage_snap_{unwritten_zid}",
        scenario,
        save_override=str(save_path),
        target_override="unwritten-debug",
        out_dir=run_dir,
        window_mode="hidden",
    )
    shots = rep.get("shots", [])
    if rep["result"] != "pass" or not shots:
        print(f"Snapshot failed: {rep.get('failures')}", file=sys.stderr)
        return 1
    src_png = Path(shots[0].get("top") or shots[0].get("both"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(src_png.read_bytes())
    print(f"Backdrop PNG saved: {out_path}")
    return 0


def encode_clip_raw_to_mp4(
    clip_raw: Path,
    out_mp4: Path,
    *,
    scale: str = "800:480",
    sheet_out: Path | None = None,
    sheet_samples: int = 48,
    cols: int = 8,
) -> dict[str, Any]:
    """Stream a PBWV raw RGB565 top-screen capture directly into ffmpeg (60/30 FPS) and build a sampled contact sheet."""
    import subprocess
    from PIL import Image

    port_dir = ROOT / "tools" / "port"
    if str(port_dir) not in sys.path:
        sys.path.insert(0, str(port_dir))
    import replay_harness as rh  # noqa: E402

    file_size = clip_raw.stat().st_size
    if file_size < 16:
        raise ValueError(f"Truncated clip.raw: {clip_raw}")
    with clip_raw.open("rb") as f:
        hdr = f.read(16)
    magic, wh, step_frames, start_frame = struct.unpack("<4I", hdr)
    if magic != 0x56574250:  # "PBWV"
        raise ValueError(f"Bad clip.raw magic 0x{magic:08x} in {clip_raw}")
    width = wh & 0xFFFF
    height = (wh >> 16) & 0xFFFF
    frame_bytes = width * height * 2
    if width == 0 or height == 0 or frame_bytes == 0:
        raise ValueError(f"Invalid clip.raw dimensions {width}x{height}")
    num_frames = (file_size - 16) // frame_bytes
    if num_frames <= 0:
        raise ValueError(f"clip.raw contains 0 frames: {clip_raw}")

    fps = 60.0 / float(max(1, step_frames))
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb565le",
            "-s",
            f"{width}x{height}",
            "-framerate",
            f"{fps:.4f}",
            "-i",
            "pipe:0",
            "-vf",
            f"scale={scale}:flags=neighbor,format=yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None
    with clip_raw.open("rb") as f:
        f.seek(16)
        remaining = num_frames * frame_bytes
        chunk_sz = frame_bytes * 16
        while remaining > 0:
            buf = f.read(min(chunk_sz, remaining))
            if not buf:
                break
            proc.stdin.write(buf)
            remaining -= len(buf)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")

    sheet_path: Path | None = None
    if sheet_out is not None:
        sample_count = min(num_frames, max(1, sheet_samples))
        if sample_count == 1:
            indices = [0]
        else:
            indices = sorted({round(i * (num_frames - 1) / (sample_count - 1)) for i in range(sample_count)})
        sample_dir = sheet_out.parent / "_sheet_frames"
        sample_dir.mkdir(parents=True, exist_ok=True)
        sampled_shots: list[dict[str, Any]] = []
        with clip_raw.open("rb") as f:
            for idx in indices:
                f.seek(16 + idx * frame_bytes)
                raw = f.read(frame_bytes)
                rgb = rh.rgb565_to_rgb888(raw, width, height)
                img = Image.frombytes("RGB", (width, height), rgb)
                gframe = start_frame + idx * max(1, step_frames)
                label = f"f_{idx:04d}"
                png = sample_dir / f"{label}_top.png"
                img.save(png)
                sampled_shots.append(
                    {
                        "label": label,
                        "game_frame": gframe,
                        "top": str(png),
                        "both": str(png),
                    }
                )
        sheet_path = rh.build_contact_sheet(sampled_shots, sheet_out, crop="top", cols=cols)

    return {
        "mp4": str(out_mp4),
        "sheet": str(sheet_path) if sheet_path else None,
        "frames": num_frames,
        "width": width,
        "height": height,
        "step_frames": step_frames,
        "fps": fps,
        "duration_sec": round(num_frames / fps, 2),
    }


def encode_frames_to_mp4(
    frames: Sequence[Path],
    out_mp4: Path,
    *,
    step_frames: int = 12,
    scale: str = "800:480",
) -> Path:
    """Encode a sorted sequence of captured 3DS top-screen PNGs into a crisp 2x nearest-neighbor MP4."""
    import shutil
    import subprocess

    if not frames:
        raise ValueError("Cannot encode MP4 from zero frames")
    seq_dir = out_mp4.parent / f"_seq_{out_mp4.stem}"
    if seq_dir.exists():
        shutil.rmtree(seq_dir)
    seq_dir.mkdir(parents=True, exist_ok=True)
    for idx, src in enumerate(frames):
        shutil.copy2(src, seq_dir / f"frame_{idx:04d}.png")

    fps = 60.0 / float(max(1, step_frames))
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            f"{fps:.4f}",
            "-i",
            str(seq_dir / "frame_%04d.png"),
            "-vf",
            f"scale={scale}:flags=neighbor,format=yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def cmd_clip(args: argparse.Namespace) -> int:
    """Capture a live hidden-Azahar 3DS widescreen MP4 clip (+ contact sheet) for a staged scene.

    Uses `shot_video` (`PBWV` raw 400x240 RGB565 stream) at native 60 FPS (`step_frames=1`, or 30 FPS
    with `step_frames=2`), streams directly into `ffmpeg` for a crisp 2x nearest-neighbor `.mp4`,
    and builds a sampled `sheet.png` contact sheet for `read_file` visual inspection.
    """
    import shutil

    port_dir = ROOT / "tools" / "port"
    for p in (str(ROOT / "tools"), str(port_dir)):
        if p not in sys.path:
            sys.path.insert(0, p)

    import replay_harness as rh  # noqa: E402
    from tools.unwritten.smoke_unwritten_story import (  # noqa: E402
        BOOT_STEPS,
        UNWRITTEN_ERA_BW1,
        UNWRITTEN_ERA_BW2,
        build_unwritten_story_save,
    )

    recipe: dict[str, Any] = {}
    if args.recipe:
        recipe = json.loads(Path(args.recipe).read_text(encoding="utf-8"))

    slug = args.slug or recipe.get("slug") or f"z{args.zone_id or recipe.get('zone_id', 0)}"
    step_frames = int(args.step if args.step > 0 else recipe.get("step_frames", 1))
    out_mp4 = (
        Path(args.out).resolve()
        if args.out
        else (ROOT / "build" / "replays" / "story_clips" / slug / f"{slug}.mp4")
    )
    run_dir = out_mp4.parent / "clip_run"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    # Either use an existing pre-built save from the recipe or synthesize one cleanly
    if recipe.get("save"):
        save_path = (ROOT / recipe["save"]).resolve() if not Path(recipe["save"]).is_absolute() else Path(recipe["save"])
    else:
        zid = int(args.zone_id if args.zone_id is not None else recipe["zone_id"])
        era_str = args.era if args.era != "auto" else recipe.get("era", "auto")
        era, raw_zid = _resolve_era_and_zone(zid, era_str)
        unwritten_zid = raw_zid + UNWRITTEN_BW1_ZONE_BASE if era == "bw1" else raw_zid
        active_era = UNWRITTEN_ERA_BW1 if era == "bw1" else UNWRITTEN_ERA_BW2
        tile_x = float(args.x if args.x is not None else recipe.get("x", 0))
        tile_z = float(args.z if args.z is not None else recipe.get("z", 0))
        flags: dict[int, int] = {}
        for k, v in (recipe.get("flags") or {}).items():
            flags[int(str(k), 0)] = int(v)
        if args.flags:
            for item in args.flags.split(","):
                if "=" in item:
                    k, v = item.split("=", 1)
                    flags[int(k.strip(), 0)] = int(v.strip(), 0)
        evars: dict[int, int] = {}
        for k, v in (recipe.get("evars") or {}).items():
            evars[int(str(k), 0)] = int(v)
        save_path = out_mp4.parent / f"{slug}.sav"
        build_unwritten_story_save(
            save_path,
            zone_id=unwritten_zid,
            tile_x=tile_x + 0.5 if tile_x == int(tile_x) else tile_x,
            tile_z=tile_z + 0.5 if tile_z == int(tile_z) else tile_z,
            world_y=int(args.y if args.y is not None else recipe.get("y", 0)),
            rotation=int(args.dir if args.dir is not None else recipe.get("dir", 0)),
            campaign_stage=int(args.stage if args.stage is not None else recipe.get("stage", 3)),
            active_era=active_era,
            flags=flags or None,
            evars=evars or None,
            base_save=str(recipe.get("base_save", "boundless-route19-starter")),
            instant_ui=bool(recipe.get("instant_ui", False)),
            text_speed=str(recipe.get("text_speed", "fast")),
        )

    pre_steps: list[dict[str, Any]] = list(recipe.get("pre_steps") or [])
    clip_actions: list[dict[str, Any]] = list(recipe.get("clip_actions") or [{"wait": 120}])
    steps: list[dict[str, Any]] = (
        list(BOOT_STEPS)
        + pre_steps
        + [{"shot_video": {"step": step_frames}, "actions": clip_actions}]
        + [{"shot_done": True}]
    )

    rep = rh.run_script_scenario(
        f"clip_{slug}",
        {
            "save": str(save_path),
            "target": str(recipe.get("target", "unwritten-debug")),
            "steps": steps,
            "crop": "top",
            "sheet": False,
            "timeout": int(recipe.get("timeout", 240)),
            "assert": {"no_fatal": True, "min_shots": 1},
        },
        save_override=str(save_path),
        target_override=str(recipe.get("target", "unwritten-debug")),
        out_dir=run_dir,
        window_mode="hidden",
    )
    rh.print_report_summary(rep)
    if rep["result"] != "pass":
        print(f"Clip capture failed: {rep.get('failures')}", file=sys.stderr)
        return 1

    clip_raw = rep.get("clip_raw")
    if clip_raw and Path(clip_raw).is_file():
        meta = encode_clip_raw_to_mp4(
            Path(clip_raw),
            out_mp4,
            sheet_out=run_dir / "sheet.png",
            sheet_samples=int(recipe.get("sheet_samples", 48)),
            cols=8,
        )
        print(
            f"Clip MP4 saved:   {out_mp4} ({meta['frames']} frames @ {meta['fps']:.1f} fps, "
            f"{meta['duration_sec']}s, {out_mp4.stat().st_size} bytes)"
        )
        print(f"Contact sheet:    {meta['sheet']}")
        return 0

    frames = [
        Path(s.get("top") or s.get("both"))
        for s in rep.get("shots", [])
        if str(s.get("label", "")).startswith("f_")
    ]
    encode_frames_to_mp4(frames, out_mp4, step_frames=step_frames)
    print(f"Clip MP4 saved:   {out_mp4} ({len(frames)} frames, {out_mp4.stat().st_size} bytes)")
    print(f"Contact sheet:    {rep.get('sheet')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    pz = sub.add_parser("zones", help="List or search BW1/BW2/Johto zones")
    pz.add_argument("--era", choices=("bw1", "bw2", "all"), default="all")
    pz.add_argument("--search", default="", help="Substring filter on place name or exact zone ID")
    pz.add_argument("--limit", type=int, default=40)
    pz.add_argument("--json", action="store_true")
    pz.set_defaults(func=cmd_zones)

    pm = sub.add_parser("map", help="Dump ASCII stage map, walkable bounds, heights, NPCs, warps, triggers, BGs")
    pm.add_argument("zone_id", type=int, help="Raw zone ID (or Unwritten >=1280 BW1 zone ID)")
    pm.add_argument("--era", choices=("auto", "bw1", "bw2"), default="auto")
    pm.add_argument("--cx", type=int, default=None, help="Optional center X tile")
    pm.add_argument("--cz", type=int, default=None, help="Optional center Z tile")
    pm.add_argument("--radius", type=int, default=10, help="Half-window radius when centered (default 10)")
    pm.add_argument("--actors", default="", help="Overlay planned actors as 'R@30:42,H@30:41,N@28:41'")
    pm.add_argument("--json", action="store_true")
    pm.set_defaults(func=cmd_map)

    pc = sub.add_parser("check-path", help="Collision-check an actor movement sequence on a real map")
    pc.add_argument("zone_id", type=int)
    pc.add_argument("--era", choices=("auto", "bw1", "bw2"), default="auto")
    pc.add_argument("--start", required=True, help="Start tile 'X,Z'")
    pc.add_argument("--moves", required=True, help="Steps like 'DOWN:3,LEFT:1'")
    pc.add_argument("--actors", default="", help="Other actor tiles as 'Rosa@30:42,Hilbert@30:41'")
    pc.add_argument("--camera-center", default="", help="Camera center 'CX,CZ' for widescreen walk-off check")
    pc.add_argument("--ignore-existing-npcs", action="store_true")
    pc.add_argument("--json", action="store_true")
    pc.set_defaults(func=cmd_check_path)

    pe = sub.add_parser(
        "existing-script",
        help="Inspect a zone's existing canonical text bank and script anchors before surgically modifying it",
    )
    pe.add_argument("zone_id", type=int)
    pe.add_argument("--era", choices=("auto", "bw1", "bw2"), default="auto")
    pe.add_argument("--start", type=int, default=None, help="First msg_id to display")
    pe.add_argument("--end", type=int, default=None, help="Last msg_id to display")
    pe.add_argument("--search", default="", help="Substring filter on message text")
    pe.add_argument("--json", action="store_true")
    pe.set_defaults(func=cmd_existing_script)

    ps = sub.add_parser("snapshot", help="Capture a live hidden-Azahar 3DS widescreen backdrop PNG")
    ps.add_argument("zone_id", type=int)
    ps.add_argument("--x", type=float, required=True)
    ps.add_argument("--z", type=float, required=True)
    ps.add_argument("--y", type=int, default=0, help="World y_fx (e.g. 65536=16.0, 589824=144.0)")
    ps.add_argument("--dir", type=int, default=0, choices=(0, 1, 2, 3), help="0=UP, 1=DOWN, 2=LEFT, 3=RIGHT")
    ps.add_argument("--era", choices=("auto", "bw1", "bw2"), default="auto")
    ps.add_argument("--stage", type=int, default=3, help="Unwritten campaign_stage (0..6)")
    ps.add_argument("--flags", default="", help="Optional comma-separated flag overrides like '0x020B=1,0x020D=1'")
    ps.add_argument("--out", default="", help="Destination PNG path (default under build/replays/story_stage/)")
    ps.set_defaults(func=cmd_snapshot)

    pcl = sub.add_parser("clip", help="Capture a live hidden-Azahar 3DS MP4 video clip (+ contact sheet) of a scene")
    pcl.add_argument("--recipe", default="", help="Declarative clip recipe JSON (save/pre_steps/clip_actions/step_frames)")
    pcl.add_argument("--slug", default="", help="Output clip slug (e.g. s1_02, s3_07)")
    pcl.add_argument("--zone-id", type=int, default=None, help="Zone ID when not using a recipe JSON")
    pcl.add_argument("--era", choices=("auto", "bw1", "bw2"), default="auto")
    pcl.add_argument("--x", type=float, default=None)
    pcl.add_argument("--z", type=float, default=None)
    pcl.add_argument("--y", type=int, default=None)
    pcl.add_argument("--dir", type=int, default=None, choices=(0, 1, 2, 3))
    pcl.add_argument("--stage", type=int, default=None)
    pcl.add_argument("--flags", default="")
    pcl.add_argument("--step", type=int, default=0, help="Capture stride in game frames (default 1 = native 60 FPS; 2 = 30 FPS)")
    pcl.add_argument("--out", default="", help="Destination MP4 path (default under build/replays/story_clips/)")
    pcl.set_defaults(func=cmd_clip)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
