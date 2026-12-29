#!/usr/bin/env python3
"""BW2 Map-Data Pathfinder & Button-Sequence Generator for pokemon-unwritten.

Parses real Nintendo DS map matrices (`a/0/0/9`), map chunk collision/behavior
grids (`a/0/0/8`), zone metadata (`a/0/1/2`), and static overworld events
(`a/1/2/6`) directly from a BW2 / Boundless Black 2 ROM, computes shortest
walkable tile paths via A*, and emits ready-to-execute button sequences
compatible with `tools/nds/nds_harness.py`, `tools/testbed.py` (`--keys`),
and `HeadlessNDS` fast-forward execution.

Examples:
  # Find a path in Aspertia City (zone 427) and print a --keys string
  .venv/bin/python3 tools/nds/map_pathfinder.py \\
      --rom build/nds/unwritten_base.nds --zone 427 --from 35,34 --to 14,12 --adjacent --ascii

  # Start from a save file's current zone & coordinates
  .venv/bin/python3 tools/nds/map_pathfinder.py \\
      --rom build/nds/unwritten_base.nds --save build/save-collection/boundless-route19-starter.sav \\
      --to 20,15 --run
"""
from __future__ import annotations

import argparse
import heapq
import json
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds"), str(ROOT / "tools" / "port")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tools.workspace import search_roots  # noqa: E402

# Gen 5 tile behavior classifications (matching tools/unwritten/base_lib.py)
WATER_BEHS = frozenset({0x10, 0x11, 0x12, 0x15, 0x17, 0x3D, 0x3E, 0x3F, 0x42, 0x43})
SHORE_BEHS = frozenset({0x41, 0x44})
WFALL_BEHS = frozenset({0x40, 0x13})
CUT_BEHS = frozenset({0x1D})
LEDGE_DIRS: dict[int, tuple[int, int]] = {
    0x72: (1, 0),
    0x73: (-1, 0),
    0x74: (0, -1),
    0x75: (0, 1),
    0x38: (1, 0),
    0x39: (-1, 0),
    0x3A: (0, -1),
    0x3B: (0, 1),
}

BLOCKED_BIT = 0x00010000

DIRS: tuple[tuple[str, int, int], ...] = (
    ("UP", 0, -1),
    ("DOWN", 0, 1),
    ("LEFT", -1, 0),
    ("RIGHT", 1, 0),
)
DELTA_TO_DIR: dict[tuple[int, int], str] = {(dx, dz): name for name, dx, dz in DIRS}

# Gen 5 overworld timing (60 FPS): walking ~16 frames/tile, running ~8 frames/tile.
FRAMES_PER_WALK_TILE = 16
FRAMES_PER_RUN_TILE = 8
TURN_SETTLE_FRAMES = 4

_BG_STRUCT = struct.Struct("<HHHH12s")
_NPC_STRUCT = struct.Struct("<13H10s")
_WARP_STRUCT = struct.Struct("<HHHHH10s")
_TRIG_STRUCT = struct.Struct("<HHHHHHHHHHH")


@dataclass
class MapGrid:
    """Walkability grid for a BW2 zone (global matrix tile coordinates)."""

    zone_id: int
    zone_name: str = ""
    tiles: dict[tuple[int, int], int] = field(default_factory=dict)
    npcs: dict[tuple[int, int], list[dict]] = field(default_factory=dict)
    warps: list[dict] = field(default_factory=list)
    triggers: list[dict] = field(default_factory=list)

    def bounds(self) -> tuple[int, int, int, int]:
        if not self.tiles:
            return (0, 0, 0, 0)
        xs = [x for x, _ in self.tiles]
        zs = [z for _, z in self.tiles]
        return (min(xs), max(xs), min(zs), max(zs))

    def is_walkable(
        self,
        x: int,
        z: int,
        *,
        allow_surf: bool = False,
        allow_waterfall: bool = False,
        allow_cut: bool = False,
        blocked_tiles: set[tuple[int, int]] | None = None,
    ) -> bool:
        pos = (x, z)
        if pos not in self.tiles:
            return False
        if blocked_tiles and pos in blocked_tiles:
            return False
        fl = self.tiles[pos]
        beh = fl & 0xFF
        if beh in LEDGE_DIRS:
            return False
        if beh in CUT_BEHS:
            return allow_cut
        if beh in WFALL_BEHS:
            return allow_surf and allow_waterfall
        if beh in SHORE_BEHS:
            return allow_surf
        if fl & BLOCKED_BIT:
            return False
        if beh in WATER_BEHS and not allow_surf:
            return False
        return True


def parse_chunk_flags(ch: bytes, cx: int, cz: int, out_grid: dict[tuple[int, int], int]) -> None:
    """Extract 32x32 tile permission/behavior u32 flags from a BW2 map chunk (`a/0/0/8`)."""
    if len(ch) < 16 or ch[:2] not in (b"WB", b"GC", b"RD"):
        return
    ts = struct.unpack_from("<I", ch, 8)[0]
    if ts + 4 > len(ch):
        return
    tw, th = struct.unpack_from("<HH", ch, ts)
    stride, f_off = (24, 20) if ch[:2] == b"RD" else (8, 4)
    if ts + 4 + tw * th * stride > len(ch):
        return
    bx, bz = cx * 32, cz * 32
    for ti in range(tw * th):
        out_grid[(bx + (ti % tw), bz + (ti // tw))] = struct.unpack_from("<I", ch, ts + 4 + ti * stride + f_off)[0]


def _decode_gen5_text_table(raw: bytes) -> list[str]:
    """Decode a Gen 5 text NARC subfile (e.g., `a/0/0/2[109]` place names)."""
    if len(raw) < 12:
        return []
    n_sections, n_entries = struct.unpack_from("<HH", raw, 0)
    if n_sections == 0 or n_entries == 0:
        return []
    sec_off = struct.unpack_from("<I", raw, 12)[0]
    if sec_off + 4 > len(raw):
        return []
    out: list[str] = []
    for i in range(n_entries):
        eoff = sec_off + 4 + i * 8
        if eoff + 8 > len(raw):
            break
        str_rel, str_len, _flags = struct.unpack_from("<IHH", raw, eoff)
        abs_off = sec_off + str_rel
        if abs_off + str_len * 2 > len(raw):
            out.append("")
            continue
        key = (0x2983 * (i + 3)) & 0xFFFF
        chars: list[str] = []
        for j in range(str_len):
            code = struct.unpack_from("<H", raw, abs_off + j * 2)[0] ^ key
            key = (((key << 3) | (key >> 13)) & 0xFFFF)
            if code == 0xFFFF:
                break
            if code == 0xFFFE:
                chars.append(" ")
            elif 0x20 <= code <= 0x7E:
                chars.append(chr(code))
            elif code == 0x00E9:
                chars.append("é")
        out.append("".join(chars))
    return out


def resolve_default_rom() -> Path:
    for base in search_roots(ROOT):
        for rel in (
            "build/nds/unwritten_base.nds",
            "build/nds/bb2_vol1.nds",
            "roms/boundless_black2.nds",
            "roms/Pokémon Black 2 (USA, Europe).nds",
        ):
            p = base / rel
            if p.is_file():
                return p
    raise FileNotFoundError("No BW2 / Boundless ROM found; pass --rom explicitly.")


def resolve_zone_id(rom, zone_spec: int | str) -> tuple[int, str]:
    """Resolve a zone ID or case-insensitive name substring against `a/0/1/2` + `a/0/0/2[109]`."""
    import ndspy.narc

    zdata = bytes(ndspy.narc.NARC(rom.getFileByName("a/0/1/2")).files[0])
    n_zones = len(zdata) // 48
    msg_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/2"))
    places = _decode_gen5_text_table(bytes(msg_narc.files[109])) if 109 < len(msg_narc.files) else []

    def zone_name(zid: int) -> str:
        pid = struct.unpack_from("<H", zdata, zid * 48 + 26)[0] & 0x3FF
        return places[pid] if pid < len(places) else f"Zone {zid}"

    if isinstance(zone_spec, int) or (isinstance(zone_spec, str) and zone_spec.strip().isdigit()):
        zid = int(zone_spec)
        if not (0 <= zid < n_zones):
            raise ValueError(f"Zone ID {zid} out of range (0..{n_zones - 1})")
        return zid, zone_name(zid)

    needle = str(zone_spec).strip().lower()
    exact: list[tuple[int, str]] = []
    partial: list[tuple[int, str]] = []
    for zid in range(n_zones):
        nm = zone_name(zid)
        low = nm.lower()
        if low == needle:
            exact.append((zid, nm))
        elif needle in low:
            partial.append((zid, nm))
    if exact:
        return exact[0]
    if partial:
        return partial[0]
    raise ValueError(f"No zone matching {zone_spec!r}")


def load_zone_grid(rom, zone_spec: int | str, *, include_neighbor_zones: bool = False) -> MapGrid:
    """Load the walkable tile grid, static NPCs, warps, and triggers for a BW2 zone."""
    import ndspy.narc

    zid, zname = resolve_zone_id(rom, zone_spec)
    zdata = bytes(ndspy.narc.NARC(rom.getFileByName("a/0/1/2")).files[0])
    rec = zdata[zid * 48 : (zid + 1) * 48]
    _area_id, mat_id, _scr_id = struct.unpack_from("<HHH", rec, 2)
    ent_id = struct.unpack_from("<H", rec, 16)[0]

    mat_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/9"))
    map_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/8"))
    ent_narc = ndspy.narc.NARC(rom.getFileByName("a/1/2/6"))

    if mat_id >= len(mat_narc.files):
        raise ValueError(f"Zone {zid} references invalid matrix {mat_id}")
    md = bytes(mat_narc.files[mat_id])
    hh, mw, mh = struct.unpack_from("<IHH", md, 0)
    nc = mw * mh
    cids = struct.unpack_from(f"<{nc}I", md, 8)
    zids = struct.unpack_from(f"<{nc}I", md, 8 + nc * 4) if hh else [zid] * nc

    grid = MapGrid(zone_id=zid, zone_name=zname)
    for cz in range(mh):
        for cx in range(mw):
            idx = cz * mw + cx
            cid = cids[idx]
            if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                continue
            if hh and not include_neighbor_zones and zids[idx] != zid:
                continue
            parse_chunk_flags(bytes(map_narc.files[cid]), cx, cz, grid.tiles)

    # Parse static NPCs, warps, and triggers from a/1/2/6
    if ent_id < len(ent_narc.files):
        ed = bytes(ent_narc.files[ent_id])
        if len(ed) >= 8:
            nb, nn, nw, nt = ed[4:8]
            pos = 8 + nb * 20
            for npc_idx in range(nn):
                if pos + 36 > len(ed):
                    break
                nv = _NPC_STRUCT.unpack_from(ed, pos)
                pos += 36
                if nv[12]:  # rail-based coordinate
                    continue
                gx, gz, gy = struct.unpack_from("<HHi", nv[13])
                grid.npcs.setdefault((gx, gz), []).append({
                    "id": nv[0],
                    "index": npc_idx,
                    "sprite": nv[1],
                    "move_code": nv[2],
                    "flag": nv[4],
                    "script": nv[5],
                    "dir": nv[6],
                    "x": gx,
                    "z": gz,
                    "y": gy,
                })
            for warp_idx in range(nw):
                if pos + 20 > len(ed):
                    break
                dzn, dwp, _u4, _tr, is_r, u = _WARP_STRUCT.unpack_from(ed, pos)
                pos += 20
                if is_r:
                    continue
                wx, wy, wz, ww, wh, _ = struct.unpack_from("<6H", u)
                if wx == 0 and wz >= 60000:
                    continue
                grid.warps.append({
                    "index": warp_idx,
                    "dest_zone": dzn,
                    "dest_warp": dwp,
                    "x": int(round(wx / 16.0)),
                    "z": int(round(wz / 16.0)),
                    "width": max(1, ww),
                    "height": max(1, wh),
                })
            for trig_idx in range(nt):
                if pos + 22 > len(ed):
                    break
                tv = _TRIG_STRUCT.unpack_from(ed, pos)
                pos += 22
                grid.triggers.append({
                    "index": trig_idx,
                    "script": tv[0],
                    "x": tv[2],
                    "z": tv[3],
                    "width": max(1, tv[4]),
                    "height": max(1, tv[5]),
                })

    return grid


def read_save_location(save_path: str | Path) -> tuple[int, int, int]:
    """Read `(zone_id, tile_x, tile_z)` from a 512 KiB vanilla or 1 MiB Boundless `.sav`."""
    from tools.port import save_factory, save_image

    raw = Path(save_path).read_bytes()
    size = len(raw)
    if size == save_factory.SAVE_SIZE_BOUNDLESS:
        banks = (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET)
        blocks = save_factory.BB2_BLOCKS
        best_base, best_cnt = -1, -1
        for base in banks:
            cnt, tsz, mag = struct.unpack_from("<III", raw, base + save_factory.BB2_FOOTER_OFFSET)
            if tsz == save_factory.BB2_TOTAL_SIZE and mag == save_factory.BB2_MAGIC and cnt > best_cnt:
                best_base, best_cnt = base, cnt
    elif size == save_factory.SAVE_SIZE_VANILLA:
        banks = (0, save_image.COPY_BYTES)
        blocks = save_image.BLOCKS
        best_base, best_cnt = -1, -1
        for base in banks:
            cnt, tsz, mag = struct.unpack_from("<III", raw, base + save_image.SAVE_BYTES - 16)
            if tsz == save_image.SAVE_BYTES and mag == save_image.MAGIC and cnt > best_cnt:
                best_base, best_cnt = base, cnt
    else:
        raise ValueError(f"Unsupported save size {size} (expected 512 KiB or 1 MiB)")

    if best_base < 0:
        raise ValueError(f"No valid BW2 save bank found in {save_path}")

    loc_off = best_base + blocks[save_factory.BLK_PLAYER][0] + 0x80
    zone_id = struct.unpack_from("<H", raw, loc_off)[0]
    fx_x, _fx_y, fx_z = struct.unpack_from("<iii", raw, loc_off + 4)
    return zone_id, int(fx_x // 65536), int(fx_z // 65536)


def find_path(
    grid: MapGrid,
    start: tuple[int, int],
    goal: tuple[int, int],
    *,
    adjacent: bool = False,
    allow_surf: bool = False,
    allow_waterfall: bool = False,
    allow_cut: bool = False,
    avoid_npcs: bool = True,
    ignore_npc_tiles: set[tuple[int, int]] | None = None,
    avoid_tiles: set[tuple[int, int]] | None = None,
    turn_penalty: float = 0.05,
) -> list[tuple[int, int]]:
    """Compute shortest tile path from `start` to `goal` (or adjacent to `goal`) using A*.

    Returns a list of `(x, z)` coordinates starting at `start` and ending at
    the reached goal tile. Raises `ValueError` if no path exists.
    """
    if start not in grid.tiles:
        raise ValueError(f"Start tile {start} is outside zone {grid.zone_id} ({grid.zone_name})")

    blocked: set[tuple[int, int]] = set(avoid_tiles or ())
    if avoid_npcs:
        for pos in grid.npcs:
            if pos != start and (not ignore_npc_tiles or pos not in ignore_npc_tiles):
                blocked.add(pos)
    if not adjacent:
        blocked.discard(goal)

    if adjacent:
        goal_set = {
            (goal[0] + dx, goal[1] + dz)
            for _, dx, dz in DIRS
            if grid.is_walkable(
                goal[0] + dx,
                goal[1] + dz,
                allow_surf=allow_surf,
                allow_waterfall=allow_waterfall,
                allow_cut=allow_cut,
                blocked_tiles=blocked,
            )
            or (goal[0] + dx, goal[1] + dz) == start
        }
        if not goal_set:
            raise ValueError(f"No walkable tile adjacent to {goal} in zone {grid.zone_id}")
    else:
        if goal != start and not grid.is_walkable(
            goal[0],
            goal[1],
            allow_surf=allow_surf,
            allow_waterfall=allow_waterfall,
            allow_cut=allow_cut,
            blocked_tiles=blocked,
        ):
            raise ValueError(f"Goal tile {goal} is not walkable in zone {grid.zone_id} (try --adjacent)")
        goal_set = {goal}

    if start in goal_set:
        return [start]

    def h(pos: tuple[int, int]) -> float:
        return min(abs(pos[0] - gx) + abs(pos[1] - gz) for gx, gz in goal_set)

    # State: (f_score, g_score, x, z, last_dir_idx)
    pq: list[tuple[float, float, int, int, int]] = [(h(start), 0.0, start[0], start[1], -1)]
    best_g: dict[tuple[int, int, int], float] = {(start[0], start[1], -1): 0.0}
    parent: dict[tuple[int, int, int], tuple[tuple[int, int, int], list[tuple[int, int]]]] = {}

    while pq:
        _f, g, x, z, prev_d = heapq.heappop(pq)
        state = (x, z, prev_d)
        if g > best_g.get(state, float("inf")):
            continue
        if (x, z) in goal_set:
            # Reconstruct tile-by-tile path
            chain: list[tuple[int, int]] = []
            cur = state
            while cur in parent:
                prev_st, step_tiles = parent[cur]
                chain.extend(reversed(step_tiles))
                cur = prev_st
            chain.append(start)
            chain.reverse()
            return chain

        for d_idx, (_dname, dx, dz) in enumerate(DIRS):
            nx, nz = x + dx, z + dz
            if (nx, nz) not in grid.tiles:
                continue
            fl = grid.tiles[(nx, nz)]
            beh = fl & 0xFF
            # Handle one-way ledges (jumping hops 2 tiles in the ledge direction)
            if beh in LEDGE_DIRS:
                ldx, ldz = LEDGE_DIRS[beh]
                if (dx, dz) != (ldx, ldz):
                    continue
                lx, lz = nx + ldx, nz + ldz
                if not grid.is_walkable(
                    lx,
                    lz,
                    allow_surf=allow_surf,
                    allow_waterfall=allow_waterfall,
                    allow_cut=allow_cut,
                    blocked_tiles=blocked,
                ):
                    continue
                step_tiles = [(nx, nz), (lx, lz)]
                dest = (lx, lz)
                step_cost = 2.0
            else:
                if not grid.is_walkable(
                    nx,
                    nz,
                    allow_surf=allow_surf,
                    allow_waterfall=allow_waterfall,
                    allow_cut=allow_cut,
                    blocked_tiles=blocked,
                ):
                    continue
                step_tiles = [(nx, nz)]
                dest = (nx, nz)
                step_cost = 1.0

            turn_cost = turn_penalty if (prev_d != -1 and prev_d != d_idx) else 0.0
            ng = g + step_cost + turn_cost
            nstate = (dest[0], dest[1], d_idx)
            if ng < best_g.get(nstate, float("inf")):
                best_g[nstate] = ng
                parent[nstate] = (state, step_tiles)
                heapq.heappush(pq, (ng + h(dest), ng, dest[0], dest[1], d_idx))

    raise ValueError(f"No walkable path from {start} to {goal} in zone {grid.zone_id} ({grid.zone_name})")


def path_to_runs(path: list[tuple[int, int]]) -> list[tuple[str, int]]:
    """Collapse a tile path into `[(direction, tile_count), ...]` runs."""
    if len(path) < 2:
        return []
    runs: list[tuple[str, int]] = []
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        dx, dz = x1 - x0, z1 - z0
        d = DELTA_TO_DIR.get((dx, dz))
        if d is None:
            raise ValueError(f"Non-orthogonal step ({x0},{z0}) -> ({x1},{z1})")
        if runs and runs[-1][0] == d:
            runs[-1] = (d, runs[-1][1] + 1)
        else:
            runs.append((d, 1))
    return runs


def facing_direction(from_tile: tuple[int, int], toward_tile: tuple[int, int]) -> str | None:
    dx = toward_tile[0] - from_tile[0]
    dz = toward_tile[1] - from_tile[1]
    if abs(dx) + abs(dz) != 1:
        return None
    return DELTA_TO_DIR.get((dx, dz))


def path_to_steps(
    path: list[tuple[int, int]],
    *,
    run: bool = False,
    frames_per_tile: int | None = None,
    gap: int = 4,
    zl: bool = False,
    face_target: tuple[int, int] | None = None,
    press_a: bool = False,
) -> list[dict]:
    """Convert a tile path into declarative NDS/3DS harness step dicts."""
    fpt = frames_per_tile if frames_per_tile is not None else (FRAMES_PER_RUN_TILE if run else FRAMES_PER_WALK_TILE)
    runs = path_to_runs(path)
    steps: list[dict] = []
    last_dir: str | None = None

    for idx, (direction, count) in enumerate(runs):
        # Add brief turn-in-place margin when changing direction
        turn_extra = TURN_SETTLE_FRAMES if (idx > 0 and direction != last_dir) else 0
        hold_frames = count * fpt + turn_extra
        if run:
            steps.append({"hold": [direction, "B"], "frames": hold_frames, "zl": zl})
        else:
            steps.append({"hold": direction, "frames": hold_frames, "zl": zl})
        if gap > 0:
            steps.append({"wait": gap, "zl": zl})
        last_dir = direction

    if face_target is not None and path:
        fdir = facing_direction(path[-1], face_target)
        if fdir and fdir != last_dir:
            steps.append({"tap": fdir, "frames": 4, "gap": 8, "zl": zl})

    if press_a:
        steps.append({"tap": "A", "frames": 6, "gap": 20, "zl": zl})

    return steps


def path_to_keys(
    path: list[tuple[int, int]],
    *,
    run: bool = False,
    frames_per_tile: int | None = None,
    gap: int = 4,
    zl: bool = False,
    face_target: tuple[int, int] | None = None,
    press_a: bool = False,
) -> str:
    """Convert a tile path into a `--keys` string compatible with `tools/testbed.py` / `nds_harness.py`."""
    fpt = frames_per_tile if frames_per_tile is not None else (FRAMES_PER_RUN_TILE if run else FRAMES_PER_WALK_TILE)
    runs = path_to_runs(path)
    tokens: list[str] = []
    suffix = "+" if zl else ""
    last_dir: str | None = None

    for idx, (direction, count) in enumerate(runs):
        turn_extra = TURN_SETTLE_FRAMES if (idx > 0 and direction != last_dir) else 0
        hold_frames = count * fpt + turn_extra
        tokens.append(f"{direction}:{hold_frames}{suffix}")
        if gap > 0:
            tokens.append(f"wait:{gap}{suffix}")
        last_dir = direction

    if face_target is not None and path:
        fdir = facing_direction(path[-1], face_target)
        if fdir and fdir != last_dir:
            tokens.append(f"{fdir}:4:8{suffix}")

    if press_a:
        tokens.append(f"A:6:20{suffix}")

    return ",".join(tokens)


def execute_path(
    nds,
    path: list[tuple[int, int]],
    *,
    run: bool = False,
    frames_per_tile: int | None = None,
    gap: int = 4,
    face_target: tuple[int, int] | None = None,
    press_a: bool = False,
) -> int:
    """Execute a computed path directly on a live `HeadlessNDS` instance in fast-forward.

    Returns total frames executed.
    """
    from tools.nds.headless_nds import BUTTON_MAP

    steps = path_to_steps(
        path,
        run=run,
        frames_per_tile=frames_per_tile,
        gap=gap,
        face_target=face_target,
        press_a=press_a,
    )
    start_frames = nds.frame_count
    for step in steps:
        if "wait" in step:
            nds.run_frames(int(step["wait"]))
        elif "hold" in step:
            btns = step["hold"] if isinstance(step["hold"], list) else [step["hold"]]
            mask = 0
            for b in btns:
                mask |= 1 << BUTTON_MAP[b.upper()]
            nds.buttons_mask |= mask
            nds.run_frames(int(step["frames"]))
            nds.buttons_mask &= ~mask
        elif "tap" in step:
            nds.tap(step["tap"], hold=int(step.get("frames", 6)), gap=int(step.get("gap", 12)))
    return nds.frame_count - start_frames


def render_ascii(
    grid: MapGrid,
    path: list[tuple[int, int]],
    *,
    goal: tuple[int, int] | None = None,
    padding: int = 3,
    allow_surf: bool = False,
) -> str:
    """Render a compact ASCII preview of the path inside the zone grid."""
    pts = list(path) + ([goal] if goal is not None else [])
    if not pts:
        return ""
    min_x = min(p[0] for p in pts) - padding
    max_x = max(p[0] for p in pts) + padding
    min_z = min(p[1] for p in pts) - padding
    max_z = max(p[1] for p in pts) + padding
    path_set = set(path)
    start = path[0] if path else None
    end = path[-1] if path else None

    rows: list[str] = [f"Zone {grid.zone_id} ({grid.zone_name}) x=[{min_x}..{max_x}] z=[{min_z}..{max_z}]"]
    for z in range(min_z, max_z + 1):
        line: list[str] = []
        for x in range(min_x, max_x + 1):
            p = (x, z)
            if p == start:
                line.append("S")
            elif goal is not None and p == goal and p != end:
                line.append("T")
            elif p == end:
                line.append("G")
            elif p in path_set:
                line.append("*")
            elif p in grid.npcs:
                line.append("N")
            elif p not in grid.tiles:
                line.append(" ")
            else:
                fl = grid.tiles[p]
                beh = fl & 0xFF
                if beh in LEDGE_DIRS:
                    line.append({(1, 0): ">", (-1, 0): "<", (0, -1): "^", (0, 1): "v"}[LEDGE_DIRS[beh]])
                elif beh in WATER_BEHS:
                    line.append("~" if not allow_surf else ",")
                elif fl & BLOCKED_BIT:
                    line.append("#")
                else:
                    line.append(".")
        rows.append(f"{z:3d} " + "".join(line))
    return "\n".join(rows)


def _parse_coord(spec: str) -> tuple[int, int]:
    parts = [p.strip() for p in spec.split(",")]
    if len(parts) != 2:
        raise ValueError(f"Invalid coordinate {spec!r}; expected X,Z")
    return (int(parts[0]), int(parts[1]))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BW2 map-data A* pathfinder and button-sequence generator")
    parser.add_argument("--rom", type=Path, default=None, help="Path to BW2 / Boundless .nds ROM")
    parser.add_argument("--zone", default=None, help="Zone ID or name substring (optional if --save is given)")
    parser.add_argument("--save", type=Path, default=None, help="Read start zone and (x,z) from a .sav file")
    parser.add_argument("--from", dest="start", default=None, help="Start tile X,Z (overrides --save coords)")
    parser.add_argument("--to", dest="goal", required=True, help="Goal tile X,Z")
    parser.add_argument("--adjacent", action="store_true", help="Stop on a walkable tile adjacent to --to and face it")
    parser.add_argument("--press-a", action="store_true", help="Append an A press at the destination")
    parser.add_argument("--run", action="store_true", help="Use running cadence (8 frames/tile) instead of walking (16)")
    parser.add_argument("--frames-per-tile", type=int, default=None, help="Override frames held per tile")
    parser.add_argument("--gap", type=int, default=4, help="Wait frames between direction changes (default: 4)")
    parser.add_argument("--zl", action="store_true", help="Append '+' (3DS ZL fast-forward) to generated --keys")
    parser.add_argument("--allow-surf", action="store_true", help="Allow walking across water tiles")
    parser.add_argument("--allow-waterfall", action="store_true", help="Allow traversing waterfalls (requires --allow-surf)")
    parser.add_argument("--allow-cut", action="store_true", help="Allow traversing Cut trees")
    parser.add_argument("--ignore-npcs", action="store_true", help="Ignore static NPC collision tiles from a/1/2/6")
    parser.add_argument("--include-neighbors", action="store_true", help="Load all chunks in the zone's matrix")
    parser.add_argument("--format", choices=("keys", "json", "steps"), default="keys", help="Output format")
    parser.add_argument("--ascii", action="store_true", help="Print an ASCII map preview of the path")
    args = parser.parse_args(argv)

    import ndspy.rom

    rom_path = args.rom or resolve_default_rom()
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    save_zone = None
    save_start = None
    if args.save is not None:
        save_zone, sx, sz = read_save_location(args.save)
        save_start = (sx, sz)

    zone_spec = args.zone if args.zone is not None else save_zone
    if zone_spec is None:
        parser.error("Provide --zone or --save")

    start = _parse_coord(args.start) if args.start else save_start
    if start is None:
        parser.error("Provide --from X,Z or --save")
    goal = _parse_coord(args.goal)

    grid = load_zone_grid(rom, zone_spec, include_neighbor_zones=args.include_neighbors)
    path = find_path(
        grid,
        start,
        goal,
        adjacent=args.adjacent,
        allow_surf=args.allow_surf,
        allow_waterfall=args.allow_waterfall,
        allow_cut=args.allow_cut,
        avoid_npcs=not args.ignore_npcs,
    )
    face_target = goal if args.adjacent else None
    runs = path_to_runs(path)
    steps = path_to_steps(
        path,
        run=args.run,
        frames_per_tile=args.frames_per_tile,
        gap=args.gap,
        zl=args.zl,
        face_target=face_target,
        press_a=args.press_a,
    )
    keys = path_to_keys(
        path,
        run=args.run,
        frames_per_tile=args.frames_per_tile,
        gap=args.gap,
        zl=args.zl,
        face_target=face_target,
        press_a=args.press_a,
    )
    est_frames = sum(int(s.get("frames", 0)) + int(s.get("wait", 0)) + int(s.get("gap", 0)) for s in steps)

    if args.ascii:
        print(render_ascii(grid, path, goal=goal, allow_surf=args.allow_surf))
        print()

    if args.format == "json":
        print(
            json.dumps(
                {
                    "zone_id": grid.zone_id,
                    "zone_name": grid.zone_name,
                    "start": list(start),
                    "goal": list(goal),
                    "reached": list(path[-1]),
                    "tiles": len(path) - 1,
                    "turns": max(0, len(runs) - 1),
                    "estimated_frames": est_frames,
                    "runs": [[d, n] for d, n in runs],
                    "keys": keys,
                    "steps": steps,
                },
                indent=2,
            )
        )
    elif args.format == "steps":
        print(json.dumps(steps, indent=2))
    else:
        print(
            f"# Zone {grid.zone_id} ({grid.zone_name}): {start} -> {path[-1]} "
            f"({len(path) - 1} tiles, {len(runs)} segment(s), ~{est_frames} frames)"
        )
        print(keys)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
