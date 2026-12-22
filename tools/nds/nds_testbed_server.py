#!/usr/bin/env python3
"""Live Headless NDS Testbed HTTP + RFC 6455 WebSocket Remote Control Server.

Wraps `tools/nds/headless_nds.py` (in-process libretro melonDS DS) in the exact
same HTTP + WebSocket JSON-RPC protocol as the 3DS `resident-debug` testbed
server (`3ds_port/nitro/src/platform/testbed_3ds.c`), giving NDS and 3DS
identical live inspection, remote control, savestate, screenshot, and mock
battle APIs with ZERO modifications required to production NDS ROMs.

Endpoints:
  - WS   /ws/debug                 JSON-RPC + real-time game event stream
  - GET  /api/v1/debug/health      Server status, frame, paused, speed
  - GET  /api/v1/debug/state       Full live game status from DS Main RAM
  - GET  /api/v1/debug/screenshot.png  Live dual-screen RGB888 PNG
  - POST /api/v1/debug/rpc         Synchronous JSON-RPC invocation

Usage:
  python3 tools/nds/nds_testbed_server.py --save boundless-route19-starter --port 18765
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import selectors
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
from collections import deque
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds"), str(ROOT / "tools" / "port")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import battle_lab  # noqa: E402
import headless_nds  # noqa: E402
import nds_harness  # noqa: E402
import save_factory  # noqa: E402
import testbed  # noqa: E402
from tools.workspace import sha256_file  # noqa: E402

PROTOCOL_VERSION = 3
NDS_CAPABILITIES = [
    "snapshot",
    "events",
    "location",
    "battle_live",
    "boundless_ext",
    "rpc",
    "input",
    "frame_control",
    "state_mutate",
    "mock_battle",
    "screenshot",
    "savestate",
    "memory",
]
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

# Verified BW2 / Boundless Black 2 live DS Main RAM addresses
ADDR_SAVEDATA_GLOBAL_PTR = 0x0209A338
SAVE_CONTROL_OFF_SV = 0x10
SAVEDATA_OFF_MAGIC = 0x0C
SAVEDATA_OFF_DATA = 0x34
SAVEDATA_MAGIC = 0x31053527

# Live save block offsets inside SaveData.data (identical to save_factory.BB2_BLOCKS)
BLK_OFF_BAG = save_factory.BB2_BLOCKS[save_factory.BLK_BAG][0]
BLK_OFF_PARTY = save_factory.BB2_BLOCKS[save_factory.BLK_PARTY][0]
BLK_OFF_TRAINER = save_factory.BB2_BLOCKS[save_factory.BLK_TRAINER][0]
BLK_OFF_PLAYER = save_factory.BB2_BLOCKS[save_factory.BLK_PLAYER][0]
BLK_OFF_EVENT_WORK = save_factory.BB2_BLOCKS[save_factory.BLK_EVENT_WORK][0]
BLK_OFF_MISC_MONEY = save_factory.BB2_BLOCKS[save_factory.BLK_MISC_MONEY][0]

BAG_POCKETS = save_factory.BAG_POCKETS
ALL_BUTTONS = tuple(headless_nds.BUTTON_MAP.keys())


def _valid_ram_ptr(addr: int) -> bool:
    return 0x02000000 <= addr <= 0x023FFF00 and (addr & 3) == 0


def _ws_accept(key: str) -> str:
    digest = hashlib.sha1((key.strip() + WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def _ws_encode_frame(opcode: int, payload: bytes) -> bytes:
    n = len(payload)
    hdr = bytearray([0x80 | (opcode & 0x0F)])
    if n < 126:
        hdr.append(n)
    elif n <= 0xFFFF:
        hdr.append(126)
        hdr.extend(struct.pack(">H", n))
    else:
        hdr.append(127)
        hdr.extend(struct.pack(">Q", n))
    return bytes(hdr) + payload


def _ws_try_decode(buf: bytearray) -> tuple[int, bytes] | None:
    if len(buf) < 2:
        return None
    b0, b1 = buf[0], buf[1]
    op = b0 & 0x0F
    masked = (b1 & 0x80) != 0
    plen = b1 & 0x7F
    pos = 2
    if plen == 126:
        if len(buf) < pos + 2:
            return None
        plen = struct.unpack_from(">H", buf, pos)[0]
        pos += 2
    elif plen == 127:
        if len(buf) < pos + 8:
            return None
        plen = struct.unpack_from(">Q", buf, pos)[0]
        pos += 8
    mask = b""
    if masked:
        if len(buf) < pos + 4:
            return None
        mask = bytes(buf[pos : pos + 4])
        pos += 4
    if len(buf) < pos + plen:
        return None
    raw = bytearray(buf[pos : pos + plen])
    del buf[: pos + plen]
    if masked:
        for i in range(len(raw)):
            raw[i] ^= mask[i & 3]
    return op, bytes(raw)


def _decode_utf16_gen5(raw: bytes) -> str:
    chars: list[str] = []
    for i in range(0, len(raw) - 1, 2):
        code = struct.unpack_from("<H", raw, i)[0]
        if code in (0x0000, 0xFFFF):
            break
        if 0x20 <= code < 0xFFFE:
            chars.append(chr(code))
    return "".join(chars)


def _parse_buttons(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, list):
        tokens = [str(x).strip().upper() for x in val]
    else:
        tokens = [t.strip().upper() for t in str(val).replace("+", ",").split(",")]
    return [t for t in tokens if t in headless_nds.BUTTON_MAP]


class NdsRamInspector:
    """Reads and mutates live BW2 / Boundless Black 2 state in 4 MiB DS Main RAM."""

    def __init__(self, nds: headless_nds.HeadlessNDS):
        self.nds = nds

    def _rd32(self, addr: int) -> int:
        return struct.unpack("<I", self.nds.read_main_ram(addr, 4))[0]

    def get_save_data_base(self) -> int:
        sc = self._rd32(ADDR_SAVEDATA_GLOBAL_PTR)
        if not _valid_ram_ptr(sc):
            return 0
        sv = self._rd32(sc + SAVE_CONTROL_OFF_SV)
        if not _valid_ram_ptr(sv):
            return 0
        magic = self._rd32(sv + SAVEDATA_OFF_MAGIC)
        if magic != SAVEDATA_MAGIC:
            return 0
        data_ptr = self._rd32(sv + SAVEDATA_OFF_DATA)
        return data_ptr if _valid_ram_ptr(data_ptr) else 0

    def read_location(self, base: int) -> dict | None:
        if not base:
            return None
        raw = self.nds.read_main_ram(base + BLK_OFF_PLAYER, 0xA8)
        zone_id = struct.unpack_from("<H", raw, 0x80)[0]
        x_raw, y_raw, z_raw = struct.unpack_from("<iii", raw, 0x84)
        rot = struct.unpack_from("<H", raw, 0x90)[0]
        return {
            "zone_id": zone_id,
            "grid_x": x_raw >> 16,
            "grid_y": y_raw >> 16,
            "grid_z": z_raw >> 16,
            "x": x_raw,
            "y": y_raw,
            "z": z_raw,
            "facing": rot,
        }

    def read_trainer(self, base: int) -> dict | None:
        if not base:
            return None
        tr_raw = self.nds.read_main_ram(base + BLK_OFF_TRAINER, 0x40)
        misc_raw = self.nds.read_main_ram(base + BLK_OFF_MISC_MONEY, 0x10)
        name = _decode_utf16_gen5(tr_raw[0x04:0x14])
        tid, sid = struct.unpack_from("<HH", tr_raw, 0x14)
        gender = tr_raw[0x21] & 1
        money, badges = struct.unpack_from("<II", misc_raw, 0x00)
        return {
            "name": name,
            "tid": tid,
            "sid": sid,
            "gender": gender,
            "money": money,
            "unova_badges": badges & 0xFF,
        }

    def read_party(self, base: int) -> list[dict]:
        if not base:
            return []
        raw = bytearray(self.nds.read_main_ram(base + BLK_OFF_PARTY, 0x534))
        count = min(6, struct.unpack_from("<I", raw, 4)[0])
        party: list[dict] = []
        for slot in range(count):
            moff = 8 + slot * 220
            pid, blocks = save_factory._pk5_decrypt_blocks(raw, moff)
            a, b, c, _d = blocks["A"], blocks["B"], blocks["C"], blocks["D"]
            species, held_item, _tid, exp = struct.unpack_from("<HHII", a, 0)
            if species == 0:
                continue
            friendship, ability = a[0x0C], a[0x0D]
            evs = list(a[0x10:0x16])
            moves = list(struct.unpack_from("<4H", b, 0))
            pp = list(b[8:12])
            iv_word = struct.unpack_from("<I", b, 0x10)[0]
            ivs = [(iv_word >> (5 * i)) & 31 for i in range(6)]
            is_egg = bool((iv_word >> 30) & 1)
            flags18 = b[0x18]
            gender = (flags18 >> 1) & 3
            form = (flags18 >> 3) & 31
            nature = b[0x19]
            nick = _decode_utf16_gen5(bytes(c[0:22]))

            # Decrypt party battle stats (0x88..0xDC) with PID
            bstats = bytearray(raw[moff + 0x88 : moff + 0xDC])
            save_factory._pk5_crypt_range(bstats, 0, len(bstats), pid)
            status = struct.unpack_from("<I", bstats, 0)[0]
            level = bstats[4]
            hp, max_hp, atk, dfn, spe, spa, spd = struct.unpack_from("<7H", bstats, 6)
            party.append({
                "slot": slot,
                "species": species,
                "form": form,
                "level": level,
                "hp": hp,
                "max_hp": max_hp,
                "status": status,
                "ability": ability,
                "held_item": held_item,
                "nature": nature,
                "egg": is_egg,
                "gender": gender,
                "exp": exp,
                "friendship": friendship,
                "nickname": nick,
                "stats": {"atk": atk, "def": dfn, "spa": spa, "spd": spd, "spe": spe},
                "ivs": [ivs[0], ivs[1], ivs[2], ivs[4], ivs[5], ivs[3]],
                "evs": [evs[0], evs[1], evs[2], evs[4], evs[5], evs[3]],
                "moves": moves,
                "pp": pp,
            })
        return party

    def read_bag(self, base: int) -> dict[str, list[dict]]:
        if not base:
            return {}
        raw = self.nds.read_main_ram(base + BLK_OFF_BAG, 0x9EC)
        out: dict[str, list[dict]] = {}
        for pname, (poff, pmax) in BAG_POCKETS.items():
            items: list[dict] = []
            for i in range(pmax):
                iid, cnt = struct.unpack_from("<HH", raw, poff + i * 4)
                if iid != 0 and cnt != 0:
                    items.append({"id": iid, "count": cnt})
            out[pname] = items
        return out

    def write_money(self, base: int, amount: int) -> int:
        clamped = max(0, min(9999999, int(amount)))
        self.nds.write_main_ram(base + BLK_OFF_MISC_MONEY, struct.pack("<I", clamped))
        return clamped

    def write_badges(self, base: int, unova_mask: int) -> int:
        cur = struct.unpack("<I", self.nds.read_main_ram(base + BLK_OFF_MISC_MONEY + 4, 4))[0]
        new_val = (cur & ~0xFF) | (int(unova_mask) & 0xFF)
        self.nds.write_main_ram(base + BLK_OFF_MISC_MONEY + 4, struct.pack("<I", new_val))
        return new_val & 0xFF

    def read_flag(self, base: int, flag_id: int) -> bool:
        if not (0 <= flag_id < 2912):
            raise ValueError(f"NDS RAM std flag_id out of range 0..2911: {flag_id}")
        off = base + BLK_OFF_EVENT_WORK + 0x35E + (flag_id >> 3)
        b = self.nds.read_main_ram(off, 1)[0]
        return bool(b & (1 << (flag_id & 7)))

    def write_flag(self, base: int, flag_id: int, val: bool) -> bool:
        if not (0 <= flag_id < 2912):
            raise ValueError(f"NDS RAM std flag_id out of range 0..2911: {flag_id}")
        off = base + BLK_OFF_EVENT_WORK + 0x35E + (flag_id >> 3)
        b = self.nds.read_main_ram(off, 1)[0]
        if val:
            b |= 1 << (flag_id & 7)
        else:
            b &= ~(1 << (flag_id & 7))
        self.nds.write_main_ram(off, bytes([b]))
        return bool(val)

    def read_work(self, base: int, work_id: int) -> int:
        idx = work_id - 0x4000 if work_id >= 0x4000 else work_id
        if not (0 <= idx < 431):
            raise ValueError(f"NDS RAM std work_id out of range: {work_id}")
        off = base + BLK_OFF_EVENT_WORK + idx * 2
        return struct.unpack("<H", self.nds.read_main_ram(off, 2))[0]

    def write_work(self, base: int, work_id: int, val: int) -> int:
        idx = work_id - 0x4000 if work_id >= 0x4000 else work_id
        if not (0 <= idx < 431):
            raise ValueError(f"NDS RAM std work_id out of range: {work_id}")
        off = base + BLK_OFF_EVENT_WORK + idx * 2
        v = int(val) & 0xFFFF
        self.nds.write_main_ram(off, struct.pack("<H", v))
        return v

    def give_bag_item(self, base: int, item_id: int, count: int, pocket: str = "items") -> int:
        if pocket not in BAG_POCKETS:
            pocket = "items"
        poff, pmax = BAG_POCKETS[pocket]
        raw = bytearray(self.nds.read_main_ram(base + BLK_OFF_BAG + poff, pmax * 4))
        empty_slot = -1
        for i in range(pmax):
            iid, cnt = struct.unpack_from("<HH", raw, i * 4)
            if iid == item_id:
                new_cnt = min(999, cnt + count)
                struct.pack_into("<HH", raw, i * 4, item_id, new_cnt)
                self.nds.write_main_ram(base + BLK_OFF_BAG + poff, bytes(raw))
                return new_cnt
            if iid == 0 and empty_slot < 0:
                empty_slot = i
        if empty_slot < 0:
            raise ValueError(f"Bag pocket {pocket!r} is full")
        new_cnt = min(999, max(1, count))
        struct.pack_into("<HH", raw, empty_slot * 4, item_id, new_cnt)
        self.nds.write_main_ram(base + BLK_OFF_BAG + poff, bytes(raw))
        return new_cnt

    def heal_party(self, base: int) -> int:
        raw = bytearray(self.nds.read_main_ram(base + BLK_OFF_PARTY, 0x534))
        count = min(6, struct.unpack_from("<I", raw, 4)[0])
        save_factory._patch_party_block(raw, 0, full_heal=True)
        self.nds.write_main_ram(base + BLK_OFF_PARTY, bytes(raw))
        return count

    def patch_party_slot(self, base: int, slot: int, spec: dict) -> dict:
        raw = bytearray(self.nds.read_main_ram(base + BLK_OFF_PARTY, 0x534))
        save_factory._patch_party_block(raw, 0, party_slots={str(slot): spec})
        self.nds.write_main_ram(base + BLK_OFF_PARTY, bytes(raw))
        party = self.read_party(base)
        return party[slot] if 0 <= slot < len(party) else {"slot": slot}


class NdsTestbedServer:
    """In-process libretro melonDS DS server exposing the unified Testbed WS/HTTP API."""

    def __init__(
        self,
        *,
        rom_path: Path,
        sav_path: Path,
        port: int = 18765,
        bind: str = "127.0.0.1",
        boot_mode: str = "continue",
        use_cache: bool = True,
        ready_file: Path | None = None,
        paused: bool = False,
    ):
        self.rom_path = rom_path
        self.sav_path = sav_path
        self.rom_sha = sha256_file(rom_path)
        self.sav_sha = sha256_file(sav_path)
        self.bind = bind
        self.port = port
        self.boot_mode = boot_mode
        self.use_cache = use_cache
        self.ready_file = ready_file

        self.core_path = nds_harness.ensure_core()
        self.nds = headless_nds.HeadlessNDS(
            rom_path=rom_path,
            sav_path=sav_path,
            core_path=self.core_path,
        )
        self.ram = NdsRamInspector(self.nds)
        if boot_mode != "none":
            nds_harness.boot_into_overworld(
                self.nds,
                rom_sha=self.rom_sha,
                sav_sha=self.sav_sha,
                mode=boot_mode,
                use_cache=use_cache,
            )

        self.paused = paused
        self.step_budget = 0
        self.fast_forward = 1  # uncapped by default for lightning-fast tests
        self.input_queue: deque[dict] = deque()
        self.hold_active = False
        self.hold_buttons: list[str] = []
        self.hold_touch: tuple[int, int] | None = None
        self.savestates: dict[str, bytes] = {}
        self._state_tmp = Path(tempfile.mkdtemp(prefix="bw2-nds-tb-"))

        self.event_seq = 0
        self.last_zone: int | None = None
        self.last_in_battle = False
        self.running = True

        self.sel = selectors.DefaultSelector()
        self.listen_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listen_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listen_sock.bind((self.bind, self.port))
        self.port = int(self.listen_sock.getsockname()[1])
        self.listen_sock.listen(8)
        self.listen_sock.setblocking(False)
        self.sel.register(self.listen_sock, selectors.EVENT_READ, data={"kind": "listen"})
        self.ws_clients: list[dict] = []

        if self.ready_file is not None:
            self.ready_file.parent.mkdir(parents=True, exist_ok=True)
            self.ready_file.write_text(
                json.dumps({
                    "ready": True,
                    "platform": "nds",
                    "bind": self.bind,
                    "port": self.port,
                    "protocol": PROTOCOL_VERSION,
                }) + "\n",
                encoding="utf-8",
            )

    def close(self) -> None:
        self.running = False
        for cl in list(self.ws_clients):
            self._close_ws(cl)
        try:
            self.sel.unregister(self.listen_sock)
        except Exception:
            pass
        try:
            self.listen_sock.close()
        except Exception:
            pass
        try:
            self.nds.close()
        except Exception:
            pass

    def _emit_event(self, event_name: str, data: dict) -> None:
        self.event_seq += 1
        msg = json.dumps({
            "type": "event",
            "seq": self.event_seq,
            "frame": self.nds.frame_count,
            "event": event_name,
            "data": data,
        }).encode("utf-8")
        frame = _ws_encode_frame(0x1, msg)
        for cl in list(self.ws_clients):
            if not cl.get("subscribed", True):
                continue
            try:
                cl["sock"].sendall(frame)
            except OSError:
                self._close_ws(cl)

    def _close_ws(self, cl: dict) -> None:
        if cl in self.ws_clients:
            self.ws_clients.remove(cl)
        try:
            self.sel.unregister(cl["sock"])
        except Exception:
            pass
        try:
            cl["sock"].close()
        except Exception:
            pass

    def _build_state(self, params: dict) -> dict:
        base = self.ram.get_save_data_base()
        include_bag = bool(params.get("include_bag", True))
        include_party = bool(params.get("include_party", True))
        include_battle = bool(params.get("include_battle", True))
        battle = battle_lab.snapshot_battle(self.nds) if include_battle else {"in_battle": False}
        in_battle = bool(battle.get("in_battle"))
        if in_battle and "foes" not in battle:
            mons_map = battle.get("mons") or {}
            active = list(battle.get("active_ids") or sorted(mons_map.keys()))
            split = 2 if len(active) >= 4 else 1
            battle["allies"] = [mons_map[i] for i in active[:split] if i in mons_map]
            battle["foes"] = [mons_map[i] for i in active[split:] if i in mons_map]
            battle.setdefault("style", "double" if len(active) >= 4 else "single")
        loc = self.ram.read_location(base)
        trainer = self.ram.read_trainer(base)
        res: dict[str, Any] = {
            "platform": "nds",
            "frame": self.nds.frame_count,
            "paused": self.paused,
            "fast_forward": self.fast_forward,
            "in_game": bool(base and trainer and trainer.get("name")),
            "in_overworld": bool(base and not in_battle),
            "in_battle": in_battle,
            "has_active_event": in_battle,
        }
        if loc is not None:
            res["location"] = loc
        if trainer is not None:
            res["trainer"] = trainer
        if include_party and base:
            res["party"] = self.ram.read_party(base)
        if include_bag and base:
            res["bag"] = self.ram.read_bag(base)
        if include_battle:
            res["battle"] = battle
        return res

    def _save_state_bytes(self) -> bytes:
        tmp = self._state_tmp / f"tmp_{os.getpid()}.state"
        self.nds.save_state(tmp)
        data = tmp.read_bytes()
        tmp.unlink(missing_ok=True)
        return data

    def _load_state_bytes(self, data: bytes) -> None:
        tmp = self._state_tmp / f"tmp_{os.getpid()}.state"
        tmp.write_bytes(data)
        self.nds.load_state(tmp)
        tmp.unlink(missing_ok=True)

    def _ensure_battle_state_isolated(self, save_slug: str = "boundless-castelia-double") -> Path:
        """Resolve or build the Turn-1 battle savestate in an isolated child process.

        libretro melonDS DS is single-instance per process, so building the cache
        in a subprocess avoids clobbering the live server's core state.
        """
        from workspace import global_store_dir, search_roots  # type: ignore

        _, save_path = nds_harness.resolve_save(save_slug)
        sav_sha = sha256_file(save_path)
        fname = f"battle_{self.rom_sha[:12]}_{sav_sha[:12]}.state"
        for cand_dir in (global_store_dir("nds-state-cache", create=False), *(r / "build" / "nds" / "state-cache" for r in search_roots())):
            cand = cand_dir / fname
            if cand.is_file() and cand.with_suffix(".state.rom_sha256").is_file():
                return cand
        code = (
            "import sys; from pathlib import Path; "
            f"sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / 'tools')!r}, {str(ROOT / 'tools' / 'nds')!r}, {str(ROOT / 'tools' / 'port')!r}]; "
            "import battle_lab; "
            f"p, _, _ = battle_lab.ensure_battle_state(Path({str(self.rom_path)!r}), save_slug={save_slug!r}); "
            "print(p)"
        )
        out = subprocess.check_output([sys.executable, "-c", code], cwd=ROOT, text=True).strip().splitlines()
        return Path(out[-1])

    def _handle_rpc(self, method: str, params: dict) -> tuple[bool, Any]:
        if method == "ping":
            return True, {
                "pong": True,
                "platform": "nds",
                "protocol": PROTOCOL_VERSION,
                "frame": self.nds.frame_count,
                "paused": self.paused,
                "fast_forward": self.fast_forward,
            }
        if method == "capabilities":
            return True, {
                "protocol": PROTOCOL_VERSION,
                "platform": "nds",
                "capabilities": list(NDS_CAPABILITIES),
            }
        if method in ("state", "request_snapshot"):
            return True, self._build_state(params)
        if method == "battle.state":
            return True, battle_lab.snapshot_battle(self.nds)
        if method == "frame.pause":
            self.paused = True
            self.step_budget = 0
            return True, {"paused": True, "frame": self.nds.frame_count}
        if method == "frame.resume":
            self.paused = False
            self.step_budget = 0
            return True, {"paused": False, "frame": self.nds.frame_count}
        if method == "frame.step":
            frames = max(1, min(6000, int(params.get("frames", 1))))
            self.nds.run_frames(frames)
            return True, {"stepped": frames, "frame": self.nds.frame_count}
        if method == "speed.set":
            if "fast_forward" in params:
                self.fast_forward = 1 if params["fast_forward"] else 0
            elif "mode" in params:
                self.fast_forward = int(params["mode"])
            return True, {"fast_forward": self.fast_forward}
        if method == "input.clear":
            self.input_queue.clear()
            self.hold_active = False
            self.hold_buttons = []
            self.hold_touch = None
            self.nds.set_buttons([])
            self.nds.clear_touch()
            return True, {"cleared": True}
        if method == "input.status":
            return True, {
                "queued_steps": len(self.input_queue),
                "step_frames_left": self.input_queue[0]["frames"] if self.input_queue else 0,
                "hold_active": self.hold_active,
                "frame": self.nds.frame_count,
            }
        if method == "input.hold":
            self.hold_active = True
            self.hold_buttons = _parse_buttons(params.get("buttons"))
            t = params.get("touch")
            self.hold_touch = (int(t[0]), int(t[1])) if isinstance(t, list) and len(t) == 2 else None
            return True, {"holding": True, "buttons": self.hold_buttons, "touch": self.hold_touch is not None}
        if method == "input.release":
            self.hold_active = False
            self.hold_buttons = []
            self.hold_touch = None
            self.nds.set_buttons([])
            self.nds.clear_touch()
            return True, {"holding": False}
        if method in ("input.tap", "input.queue"):
            steps_in = params.get("steps")
            queued = 0
            if isinstance(steps_in, list):
                for st in steps_in:
                    btns = _parse_buttons(st.get("buttons", st.get("button")))
                    t = st.get("touch")
                    touch = (int(t[0]), int(t[1])) if isinstance(t, list) and len(t) == 2 else None
                    frames = max(1, int(st.get("frames", 6)))
                    gap = max(0, int(st.get("gap", 0)))
                    self.input_queue.append({"buttons": btns, "touch": touch, "frames": frames})
                    queued += 1
                    if gap > 0:
                        self.input_queue.append({"buttons": [], "touch": None, "frames": gap})
                        queued += 1
            else:
                btns = _parse_buttons(params.get("buttons", params.get("button")))
                t = params.get("touch")
                touch = (int(t[0]), int(t[1])) if isinstance(t, list) and len(t) == 2 else None
                frames = max(1, int(params.get("frames", 6)))
                gap = max(0, int(params.get("gap", 14)))
                repeat = max(1, min(64, int(params.get("repeat", 1))))
                for _ in range(repeat):
                    self.input_queue.append({"buttons": btns, "touch": touch, "frames": frames})
                    queued += 1
                    if gap > 0:
                        self.input_queue.append({"buttons": [], "touch": None, "frames": gap})
                        queued += 1
            return True, {"queued": queued, "frame": self.nds.frame_count}
        if method == "screenshot":
            w, h, rgb = self.nds.get_rgb_frame()
            label = str(params.get("label", "live"))
            out_path = self._state_tmp / f"nds_shot_{label}.png"
            testbed.write_png_rgb(out_path, w, h, rgb)
            return True, {
                "ok": True,
                "frame": self.nds.frame_count,
                "png_path": str(out_path),
                "http_path": "/api/v1/debug/screenshot.png",
                "width": w,
                "height": h,
            }
        if method == "savestate.save":
            name = str(params.get("name", "default"))
            self.savestates[name] = self._save_state_bytes()
            return True, {"saved": name, "bytes": len(self.savestates[name]), "frame": self.nds.frame_count}
        if method == "savestate.load":
            name = str(params.get("name", "default"))
            if name not in self.savestates:
                return False, f"unknown savestate {name!r}"
            self._load_state_bytes(self.savestates[name])
            self.nds.run_frames(1)
            return True, {"loaded": name, "frame": self.nds.frame_count}
        if method == "savestate.list":
            return True, {"savestates": sorted(self.savestates.keys())}
        if method == "memory.read":
            addr = int(params["addr"], 0) if isinstance(params["addr"], str) else int(params["addr"])
            size = max(1, min(4096, int(params.get("size", 16))))
            data = self.nds.read_main_ram(addr, size)
            return True, {"addr": f"0x{addr:08x}", "size": size, "hex": data.hex()}
        if method == "memory.write":
            addr = int(params["addr"], 0) if isinstance(params["addr"], str) else int(params["addr"])
            raw = bytes.fromhex(str(params["hex"]))
            self.nds.write_main_ram(addr, raw)
            return True, {"addr": f"0x{addr:08x}", "written": len(raw)}

        # Live RAM mutations (requires loaded SaveData in RAM)
        base = self.ram.get_save_data_base()
        if method == "money.set":
            if not base:
                return False, "not in game"
            return True, {"money": self.ram.write_money(base, int(params.get("amount", 0)))}
        if method == "badges.set":
            if not base:
                return False, "not in game"
            if "unova_mask" in params:
                mask = int(params["unova_mask"])
            else:
                cnt = max(0, min(8, int(params.get("count", 0))))
                mask = (1 << cnt) - 1
            return True, {"unova_badges": self.ram.write_badges(base, mask)}
        if method == "flag.get":
            if not base:
                return False, "not in game"
            fid = int(params["flag_id"])
            return True, {"flag_id": fid, "value": self.ram.read_flag(base, fid)}
        if method == "flag.set":
            if not base:
                return False, "not in game"
            fid = int(params["flag_id"])
            return True, {"flag_id": fid, "value": self.ram.write_flag(base, fid, bool(params.get("value", True)))}
        if method == "work.get":
            if not base:
                return False, "not in game"
            wid = int(params["work_id"])
            return True, {"work_id": wid, "value": self.ram.read_work(base, wid)}
        if method == "work.set":
            if not base:
                return False, "not in game"
            wid = int(params["work_id"])
            return True, {"work_id": wid, "value": self.ram.write_work(base, wid, int(params.get("value", 0)))}
        if method == "bag.give":
            if not base:
                return False, "not in game"
            iid = int(params["item_id"])
            cnt = int(params.get("count", 1))
            pocket = str(params.get("pocket", "items"))
            return True, {"item_id": iid, "count": self.ram.give_bag_item(base, iid, cnt, pocket=pocket)}
        if method == "party.heal":
            if not base:
                return False, "not in game"
            return True, {"healed": True, "party_count": self.ram.heal_party(base)}
        if method == "party.set":
            if not base:
                return False, "not in game"
            slot = int(params.get("slot", 0))
            return True, self.ram.patch_party_slot(base, slot, params)

        # Mock battle & mid-battle hooks on NDS via cached Turn-1 savestate + battle_lab RAM patching
        if method == "battle.trigger":
            self.savestates.setdefault("_pre_battle", self._save_state_bytes())
            bstate_path = self._ensure_battle_state_isolated()
            self.nds.load_state(bstate_path)
            self.nds.run_frames(2)
            # Patch player and/or foe BattleMons live in both client + server BattlePokemonCon!
            snap = battle_lab.snapshot_battle(self.nds)
            active = snap.get("active_ids", [])
            player_party = params.get("player_party") or []
            foe_party = params.get("foe_party") or []
            if not foe_party and "species" in params:
                foe_party = [params]
            if player_party and len(active) >= 1:
                player_ids = [int(i) for i in (active[:2] if len(active) >= 4 else active[:1])]
                for idx, pspec in enumerate(player_party[: len(player_ids)]):
                    battle_lab.patch_battle_mon_in_ram(self.nds, player_ids[idx], pspec)
            if foe_party:
                foe_ids = [int(i) for i in (active[2:] if len(active) >= 4 else active[1:])]
                for idx, fspec in enumerate(foe_party[: len(foe_ids)]):
                    battle_lab.patch_battle_mon_in_ram(self.nds, foe_ids[idx], fspec)
            self.nds.run_frames(2)
            return True, {
                "triggered": True,
                "mode": params.get("mode", "wild"),
                "battle": battle_lab.snapshot_battle(self.nds),
            }
        if method == "battle.patch_mon":
            mon_id = int(params.get("mon_id", 0))
            notes = battle_lab.patch_battle_mon_in_ram(self.nds, mon_id, params)
            return True, {"patched": True, "mon_id": mon_id, "notes": notes}
        if method == "battle.force_end":
            if "_pre_battle" in self.savestates:
                self._load_state_bytes(self.savestates["_pre_battle"])
                self.nds.run_frames(2)
                return True, {"ended": True, "restored_pre_battle": True}
            return False, "no pre-battle savestate stored"
        if method == "shutdown":
            self.running = False
            return True, {"shutting_down": True}

        return False, f"unknown method: {method}"

    def _handle_http_client(self, sock: socket.socket) -> None:
        sock.settimeout(1.5)
        buf = bytearray()
        try:
            while b"\r\n\r\n" not in buf and len(buf) < 65536:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf.extend(chunk)
        except OSError:
            sock.close()
            return
        idx = buf.find(b"\r\n\r\n")
        if idx < 0:
            sock.close()
            return
        head = buf[:idx].decode("utf-8", "replace")
        body_raw = bytearray(buf[idx + 4 :])
        lines = head.split("\r\n")
        parts = lines[0].split()
        if len(parts) < 2:
            sock.close()
            return
        method, path = parts[0], parts[1].split("?", 1)[0]
        headers: dict[str, str] = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        if method == "GET" and path in ("/ws/debug", "/ws"):
            ws_key = headers.get("sec-websocket-key", "")
            if not ws_key:
                sock.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
                sock.close()
                return
            resp = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {_ws_accept(ws_key)}\r\n\r\n"
            ).encode("ascii")
            sock.sendall(resp)
            sock.setblocking(False)
            cl = {"kind": "ws", "sock": sock, "rx": bytearray(), "subscribed": True}
            self.ws_clients.append(cl)
            self.sel.register(sock, selectors.EVENT_READ, data=cl)
            hello = json.dumps({
                "type": "hello",
                "protocol": PROTOCOL_VERSION,
                "platform": "nds",
                "port": self.port,
                "frame": self.nds.frame_count,
                "paused": self.paused,
                "capabilities": list(NDS_CAPABILITIES),
            }).encode("utf-8")
            try:
                sock.sendall(_ws_encode_frame(0x1, hello))
            except OSError:
                self._close_ws(cl)
            return

        def send_http(status: str, ctype: str, data: bytes) -> None:
            hdr = (
                f"HTTP/1.1 {status}\r\n"
                f"Content-Type: {ctype}\r\n"
                f"Content-Length: {len(data)}\r\n"
                f"Access-Control-Allow-Origin: *\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("ascii")
            try:
                sock.sendall(hdr + data)
            finally:
                sock.close()

        if method == "GET" and path in ("/api/v1/debug/health", "/api/v1/health"):
            payload = json.dumps({
                "ok": True,
                "platform": "nds",
                "protocol": PROTOCOL_VERSION,
                "port": self.port,
                "frame": self.nds.frame_count,
                "paused": self.paused,
                "fast_forward": self.fast_forward,
                "handler_ready": True,
                "capabilities": list(NDS_CAPABILITIES),
            }).encode("utf-8")
            send_http("200 OK", "application/json", payload)
            return

        if method == "GET" and path == "/api/v1/debug/state":
            ok, res = self._handle_rpc("state", {})
            send_http("200 OK" if ok else "500 Internal Server Error", "application/json",
                      json.dumps(res).encode("utf-8"))
            return

        if method == "GET" and path == "/api/v1/debug/screenshot.png":
            w, h, rgb = self.nds.get_rgb_frame()
            tmp = self._state_tmp / "http_shot.png"
            testbed.write_png_rgb(tmp, w, h, rgb)
            send_http("200 OK", "image/png", tmp.read_bytes())
            return

        if method == "POST" and path == "/api/v1/debug/rpc":
            clen = int(headers.get("content-length", "0"))
            while len(body_raw) < clen:
                chunk = sock.recv(min(4096, clen - len(body_raw)))
                if not chunk:
                    break
                body_raw.extend(chunk)
            try:
                req = json.loads(body_raw.decode("utf-8"))
                ok, res = self._handle_rpc(str(req["method"]), dict(req.get("params") or {}))
                out = {"ok": True, "result": res} if ok else {"ok": False, "error": str(res)}
                send_http("200 OK" if ok else "400 Bad Request", "application/json",
                          json.dumps(out).encode("utf-8"))
            except Exception as exc:
                send_http("400 Bad Request", "application/json",
                          json.dumps({"ok": False, "error": str(exc)}).encode("utf-8"))
            return

        send_http("404 Not Found", "application/json", b'{"ok":false,"error":"not found"}')

    def _poll_ws_client(self, cl: dict) -> None:
        try:
            chunk = cl["sock"].recv(8192)
        except BlockingIOError:
            return
        except OSError:
            self._close_ws(cl)
            return
        if not chunk:
            self._close_ws(cl)
            return
        cl["rx"].extend(chunk)
        while True:
            decoded = _ws_try_decode(cl["rx"])
            if decoded is None:
                break
            op, payload = decoded
            if op == 0x8:
                self._close_ws(cl)
                return
            if op == 0x9:
                try:
                    cl["sock"].sendall(_ws_encode_frame(0xA, payload))
                except OSError:
                    self._close_ws(cl)
                    return
            elif op == 0x1:
                try:
                    req = json.loads(payload.decode("utf-8"))
                except Exception:
                    continue
                req_id = req.get("id", 0)
                method = str(req.get("method") or req.get("type") or "")
                params = dict(req.get("params") or {})
                if method == "events.subscribe":
                    cl["subscribed"] = True
                    ok, res = True, {"subscribed": True}
                elif method == "events.unsubscribe":
                    cl["subscribed"] = False
                    ok, res = True, {"subscribed": False}
                else:
                    try:
                        ok, res = self._handle_rpc(method, params)
                    except Exception as exc:
                        ok, res = False, str(exc)
                resp = (
                    {"type": "response", "id": req_id, "ok": True, "result": res}
                    if ok
                    else {"type": "response", "id": req_id, "ok": False, "error": str(res)}
                )
                try:
                    cl["sock"].sendall(_ws_encode_frame(0x1, json.dumps(resp).encode("utf-8")))
                except OSError:
                    self._close_ws(cl)
                    return

    def _step_emulation(self) -> None:
        if self.paused:
            return
        frames_to_run = 4 if self.fast_forward == 1 else 1
        for _ in range(frames_to_run):
            if self.input_queue:
                st = self.input_queue[0]
                self.nds.set_buttons(st["buttons"])
                if st["touch"] is not None:
                    self.nds.set_touch(*st["touch"])
                else:
                    self.nds.clear_touch()
                self.nds.run_frames(1)
                st["frames"] -= 1
                if st["frames"] <= 0:
                    self.input_queue.popleft()
                    if not self.input_queue:
                        self.nds.set_buttons([])
                        self.nds.clear_touch()
                        self._emit_event("input_done", {"queue_empty": True})
            elif self.hold_active:
                self.nds.set_buttons(self.hold_buttons)
                if self.hold_touch is not None:
                    self.nds.set_touch(*self.hold_touch)
                else:
                    self.nds.clear_touch()
                self.nds.run_frames(1)
            else:
                self.nds.run_frames(1)

        # Periodic lightweight transition detection (zone / battle state)
        if (self.nds.frame_count % 15) == 0:
            base = self.ram.get_save_data_base()
            if base:
                loc = self.ram.read_location(base)
                if loc and loc["zone_id"] != self.last_zone:
                    prev = self.last_zone
                    self.last_zone = loc["zone_id"]
                    if prev is not None:
                        self._emit_event("zone_changed", {"zone_id": loc["zone_id"], "prev_zone_id": prev})
            in_b = bool(battle_lab.snapshot_battle(self.nds).get("in_battle"))
            if in_b != self.last_in_battle:
                self.last_in_battle = in_b
                self._emit_event("battle_start" if in_b else "battle_end", {"in_battle": in_b})

    def serve_forever(self) -> None:
        try:
            while self.running:
                timeout = 0.01 if self.paused else 0.001
                for key, _ in self.sel.select(timeout=timeout):
                    info = key.data
                    if info["kind"] == "listen":
                        try:
                            cfd, _ = self.listen_sock.accept()
                            cfd.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                            self._handle_http_client(cfd)
                        except OSError:
                            pass
                    elif info["kind"] == "ws":
                        self._poll_ws_client(info)
                self._step_emulation()
                if not self.paused and self.fast_forward == 0:
                    time.sleep(1.0 / 60.0)
        finally:
            self.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", required=True, help="Save catalog ID or .sav path")
    parser.add_argument("--variant", default="vol2", help="NDS ROM variant (vol2, vol1)")
    parser.add_argument("--rom", default=None, help="Explicit .nds ROM path")
    parser.add_argument("--port", type=int, default=18765, help="TCP port (0 for ephemeral)")
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--boot", choices=("continue", "cgear_no", "none"), default="continue")
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--paused", action="store_true")
    parser.add_argument("--ready-file", type=Path, default=None)
    args = parser.parse_args(argv)

    rom_path = nds_harness.resolve_rom(variant=args.variant, explicit=args.rom)
    _, sav_path = nds_harness.resolve_save(args.save)
    srv = NdsTestbedServer(
        rom_path=rom_path,
        sav_path=sav_path,
        port=args.port,
        bind=args.bind,
        boot_mode=args.boot,
        use_cache=not args.no_cache,
        ready_file=args.ready_file,
        paused=args.paused,
    )

    def _stop(_sig: int, _frm: Any) -> None:
        srv.running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    print(f"[nds-testbed] listening on http://{srv.bind}:{srv.port} (ws://{srv.bind}:{srv.port}/ws/debug)", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
