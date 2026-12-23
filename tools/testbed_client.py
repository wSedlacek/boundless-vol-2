#!/usr/bin/env python3
"""Unified Live Testbed WebSocket Client, Session Launcher & Mock Battle Simulator.

Speaks the exact same zero-dependency RFC 6455 WebSocket + HTTP JSON-RPC protocol
across BOTH platforms:
  - New Nintendo 3DS (`resident-debug`, `PORT_DEBUG=1`, hidden Azahar sandbox OR
    real 3DS hardware over LAN)
  - Nintendo DS (`tools/nds/nds_testbed_server.py` wrapping in-process libretro
    melonDS DS)

Provides:
  - `TestbedClient`: pure-stdlib WebSocket + HTTP client with `rpc()`, `state()`,
    `wait_for()`, `input_tap()`, `input_macro()`, `warp()`, `party_set()`,
    `bag_give()`, `trigger_battle()`, `battle_patch_mon()`, `battle_set_field()`,
    `battle_force_end()`, `screenshot()`, `pause()`, `step()`, `resume()`,
    `set_speed()`, `savestate_save()`, `savestate_load()`.
  - `TestbedSession`: context manager that boots an isolated hidden Azahar 3DS
    sandbox or NDS testbed server on a free ephemeral localhost port, connects
    automatically over WebSocket, and cleans up cleanly on exit.
  - `BattleSimulator`: high-level declarative mock battle & move/ability/animation
    test runner working identically on NDS and 3DS.
"""
from __future__ import annotations

import atexit
import base64
import json
import secrets
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds"), str(ROOT / "tools" / "port")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import battle_driver  # noqa: E402
import replay_harness  # noqa: E402
import run_azahar_test  # noqa: E402
import testbed  # noqa: E402


def find_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _ws_encode_client_frame(opcode: int, payload: bytes) -> bytes:
    mask = secrets.token_bytes(4)
    n = len(payload)
    hdr = bytearray([0x80 | (opcode & 0x0F)])
    if n < 126:
        hdr.append(0x80 | n)
    elif n <= 0xFFFF:
        hdr.append(0x80 | 126)
        hdr.extend(struct.pack(">H", n))
    else:
        hdr.append(0x80 | 127)
        hdr.extend(struct.pack(">Q", n))
    hdr.extend(mask)
    masked = bytearray(payload)
    for i in range(n):
        masked[i] ^= mask[i & 3]
    return bytes(hdr) + bytes(masked)


class TestbedError(RuntimeError):
    """Raised when a remote testbed RPC returns an error or times out."""


class TestbedClient:
    """Pure-stdlib RFC 6455 WebSocket + HTTP JSON-RPC client for NDS & 3DS."""

    def __init__(self, host: str = "127.0.0.1", port: int = 18765, timeout: float = 10.0):
        self.host = host
        self.port = int(port)
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._rx = bytearray()
        self._next_id = 1
        self.events: list[dict] = []
        self.hello: dict | None = None
        self.platform: str = "unknown"

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def connect(self, timeout: float | None = None) -> dict:
        t = timeout if timeout is not None else self.timeout
        sock = socket.create_connection((self.host, self.port), timeout=t)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.settimeout(t)
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        req = (
            f"GET /ws/debug HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        sock.sendall(req)

        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                sock.close()
                raise TestbedError("WebSocket handshake closed before response")
            buf.extend(chunk)
        idx = buf.find(b"\r\n\r\n")
        head = buf[:idx].decode("utf-8", "replace")
        if "101 " not in head.splitlines()[0]:
            sock.close()
            raise TestbedError(f"WebSocket upgrade failed: {head.splitlines()[0]}")
        self.sock = sock
        self._rx = bytearray(buf[idx + 4 :])

        # Read initial hello frame (LiveSync v3 capability negotiation)
        msg = self._recv_message(timeout=t)
        self.hello = msg
        self.platform = str(msg.get("platform", "unknown"))
        self.protocol = int(msg.get("protocol", 0))
        raw_caps = msg.get("capabilities")
        self.capabilities: set[str] = {str(c) for c in raw_caps} if isinstance(raw_caps, list) else set()
        return msg

    def has_capability(self, cap: str) -> bool:
        return cap in self.capabilities

    def require_capability(self, cap: str) -> None:
        if cap not in self.capabilities:
            raise TestbedError(
                f"Server ({self.platform}, protocol={self.protocol}) does not advertise capability {cap!r}; "
                f"available={sorted(self.capabilities)}"
            )

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.sendall(_ws_encode_client_frame(0x8, b""))
            except OSError:
                pass
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def __enter__(self) -> "TestbedClient":
        self.connect()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _pop_frame(self) -> tuple[int, bytes] | None:
        buf = self._rx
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

    def _recv_message(self, timeout: float | None = None) -> dict:
        assert self.sock is not None, "TestbedClient is not connected"
        deadline = time.monotonic() + (timeout if timeout is not None else self.timeout)
        while True:
            frame = self._pop_frame()
            if frame is not None:
                op, payload = frame
                if op == 0x8:
                    raise TestbedError("WebSocket closed by server")
                if op == 0x9:
                    self.sock.sendall(_ws_encode_client_frame(0xA, payload))
                    continue
                if op == 0xA:
                    continue
                if op == 0x1:
                    return json.loads(payload.decode("utf-8"))
                continue
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError("Timed out waiting for WebSocket message")
            self.sock.settimeout(min(0.25, rem))
            try:
                chunk = self.sock.recv(16384)
            except socket.timeout:
                continue
            if not chunk:
                raise TestbedError("WebSocket EOF")
            self._rx.extend(chunk)

    def poll_events(self, wait_s: float = 0.0) -> list[dict]:
        """Drain any buffered/arriving WebSocket events without blocking indefinitely."""
        assert self.sock is not None
        out: list[dict] = []
        deadline = time.monotonic() + max(0.0, wait_s)
        while True:
            rem = max(0.0, deadline - time.monotonic())
            try:
                msg = self._recv_message(timeout=rem if rem > 0 else 0.001)
                if msg.get("type") == "event":
                    self.events.append(msg)
                    out.append(msg)
            except TimeoutError:
                break
        return out

    def rpc(self, method: str, params: dict | None = None, *, timeout: float | None = None) -> Any:
        assert self.sock is not None, "TestbedClient is not connected"
        req_id = self._next_id
        self._next_id += 1
        payload = json.dumps({"id": req_id, "method": method, "params": params or {}}).encode("utf-8")
        self.sock.sendall(_ws_encode_client_frame(0x1, payload))
        deadline = time.monotonic() + (timeout if timeout is not None else self.timeout)
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"RPC {method!r} timed out")
            msg = self._recv_message(timeout=rem)
            if msg.get("type") == "event":
                self.events.append(msg)
                continue
            if msg.get("type") == "response" and msg.get("id") == req_id:
                if not msg.get("ok"):
                    raise TestbedError(f"RPC {method!r} failed: {msg.get('error')}")
                return msg.get("result")

    # ---- High-level Inspection ----

    def ping(self) -> dict:
        return self.rpc("ping")

    def get_capabilities(self) -> dict:
        res = self.rpc("capabilities")
        raw_caps = res.get("capabilities") if isinstance(res, dict) else None
        if isinstance(raw_caps, list):
            self.capabilities = {str(c) for c in raw_caps}
        return res

    def state(self, *, include_bag: bool = True, include_party: bool = True, include_battle: bool = True) -> dict:
        return self.rpc("state", {
            "include_bag": include_bag,
            "include_party": include_party,
            "include_battle": include_battle,
        })

    def battle_state(self) -> dict:
        return self.rpc("battle.state")

    # ---- Event-driven & Predicate Waits (Zero Guesswork!) ----

    def wait_for_event(self, event_name: str, *, predicate: Callable[[dict], bool] | None = None, timeout: float = 15.0) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            rem = max(0.05, deadline - time.monotonic())
            try:
                msg = self._recv_message(timeout=min(0.25, rem))
            except TimeoutError:
                continue
            if msg.get("type") == "event":
                self.events.append(msg)
                if msg.get("event") == event_name and (predicate is None or predicate(msg)):
                    return msg
        raise TimeoutError(f"Timed out waiting for event {event_name!r}")

    def wait_until(
        self,
        predicate: Callable[[dict], bool],
        *,
        timeout: float = 15.0,
        poll_interval: float = 0.08,
        include_bag: bool = False,
        include_party: bool = False,
    ) -> dict:
        deadline = time.monotonic() + timeout
        last_st: dict = {}
        while time.monotonic() < deadline:
            last_st = self.state(include_bag=include_bag, include_party=include_party, include_battle=True)
            if predicate(last_st):
                return last_st
            time.sleep(poll_interval)
        raise TimeoutError(f"wait_until timed out after {timeout:.1f}s (last state frame={last_st.get('frame')})")

    # ---- Remote Input, Speed, Frame Stepping & Clock ----

    def input_tap(
        self,
        buttons: str | list[str] | None = None,
        *,
        touch: tuple[int, int] | list[int] | None = None,
        frames: int = 6,
        gap: int = 14,
        repeat: int = 1,
        zl: bool | None = None,
        wait_done: bool = False,
        timeout: float = 60.0,
    ) -> dict:
        p: dict[str, Any] = {"frames": frames, "gap": gap, "repeat": repeat}
        if buttons is not None:
            p["buttons"] = buttons if isinstance(buttons, str) else "+".join(buttons)
        if touch is not None:
            p["touch"] = [int(touch[0]), int(touch[1])]
        if zl is not None:
            p["zl"] = bool(zl)
        res = self.rpc("input.tap", p)
        if wait_done:
            self.wait_input_idle(timeout=timeout)
        return res

    def input_hold(self, buttons: str | list[str] | None = None, *, touch: tuple[int, int] | None = None) -> dict:
        p: dict[str, Any] = {}
        if buttons is not None:
            p["buttons"] = buttons if isinstance(buttons, str) else "+".join(buttons)
        if touch is not None:
            p["touch"] = [int(touch[0]), int(touch[1])]
        return self.rpc("input.hold", p)

    def input_release(self) -> dict:
        return self.rpc("input.release")

    def input_clear(self) -> dict:
        return self.rpc("input.clear")

    def wait_input_idle(self, *, timeout: float = 60.0, poll_interval: float = 0.04) -> dict:
        """Block until the server's live input queue has drained completely."""
        deadline = time.monotonic() + timeout
        last: dict = {}
        while time.monotonic() < deadline:
            last = self.rpc("input.status")
            if int(last.get("queued_steps", 0)) == 0:
                return last
            time.sleep(poll_interval)
        raise TimeoutError(
            f"Timed out after {timeout:.1f}s waiting for input queue to drain "
            f"(remaining={last.get('queued_steps')})"
        )

    def input_queue(
        self,
        steps: list[dict],
        *,
        wait_done: bool = True,
        timeout: float = 60.0,
        chunk_size: int | None = None,
    ) -> dict:
        """Send a list of structured input steps, chunking safely for 3DS queue/payload limits."""
        if not steps:
            return {"queued": 0}
        total_queued = 0
        last_res: dict = {"queued": 0}
        # 3DS uses a fixed 256-slot C ring buffer & 4 KB request cap; NDS uses a Python deque
        # so sending all steps atomically avoids inter-chunk idle-frame drift.
        eff_chunk = chunk_size if chunk_size is not None else (24 if self.platform == "3ds" else 4096)
        batch = max(1, int(eff_chunk))
        for i in range(0, len(steps), batch):
            chunk = steps[i : i + batch]
            last_res = self.rpc("input.queue", {"steps": chunk})
            total_queued += int(last_res.get("queued", len(chunk)))
            if wait_done or (i + batch) < len(steps):
                self.wait_input_idle(timeout=timeout)
        return {"queued": total_queued, "frame": last_res.get("frame")}

    def input_macro(self, keys_spec: str, *, zl: bool = False, wait_done: bool = True, timeout: float = 60.0) -> dict:
        """Execute a `tools/testbed.py` macro string live over WebSocket."""
        raw_steps = testbed.parse_adhoc_keys(keys_spec, zl=zl)
        qsteps: list[dict] = []
        for st in raw_steps:
            if "wait" in st:
                qsteps.append({"frames": int(st["wait"]), "zl": bool(st.get("zl", zl))})
            elif "touch" in st:
                xy = st["touch"]
                qsteps.append({
                    "touch": [int(xy[0]), int(xy[1])],
                    "frames": int(st.get("frames", 6)),
                    "gap": int(st.get("gap", 14)),
                    "zl": bool(st.get("zl", zl)),
                })
            elif "tap" in st:
                for _ in range(int(st.get("repeat", 1))):
                    qsteps.append({
                        "buttons": str(st["tap"]),
                        "frames": int(st.get("frames", 6)),
                        "gap": int(st.get("gap", 14)),
                        "zl": bool(st.get("zl", zl)),
                    })
            elif "hold" in st:
                qsteps.append({
                    "buttons": str(st["hold"]),
                    "frames": int(st.get("frames", 20)),
                    "gap": int(st.get("gap", 0)),
                    "zl": bool(st.get("zl", zl)),
                })
        return self.input_queue(qsteps, wait_done=wait_done, timeout=timeout)

    def pause(self) -> dict:
        return self.rpc("frame.pause")

    def resume(self) -> dict:
        return self.rpc("frame.resume")

    def step(self, frames: int = 1) -> dict:
        return self.rpc("frame.step", {"frames": int(frames)})

    def set_speed(self, *, fast_forward: bool) -> dict:
        return self.rpc("speed.set", {"fast_forward": bool(fast_forward)})

    def set_clock(self, unix_sec: int | None = None, *, reset: bool = False) -> dict:
        self.require_capability("clock_override")
        return self.rpc("clock.set", {"reset": True} if reset else {"unix_sec": int(unix_sec or 0)})

    # ---- Screenshots & Animation Burst Capture ----

    def screenshot(self, dest: Path, *, label: str = "live") -> dict:
        """Grab a live pixel-exact dual-screen screenshot PNG from NDS or 3DS."""
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if self.platform == "3ds":
            url = f"{self.base_url}/api/v1/debug/screenshot.raw"
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                blob = resp.read()
            raw_tmp = dest.with_suffix(".raw")
            raw_tmp.write_bytes(blob)
            try:
                decoded = replay_harness.decode_shot_raw(raw_tmp, dest.parent, label=dest.stem)
            finally:
                raw_tmp.unlink(missing_ok=True)
            return decoded
        url = f"{self.base_url}/api/v1/debug/screenshot.png"
        with urllib.request.urlopen(url, timeout=self.timeout) as resp:
            png_bytes = resp.read()
        dest.write_bytes(png_bytes)
        return {"label": label, "both": str(dest)}

    def arm_anim_capture(self, *, every: int = 2, max_frames: int = 24, prefix: str = "anim") -> dict:
        self.require_capability("anim_capture")
        return self.rpc("anim.capture", {"armed": True, "every": every, "max_frames": max_frames, "prefix": prefix})

    # ---- World, Party, Bag, Progression & Savestate Mutations ----

    def warp(self, zone_id: int, x: int = 0, z: int = 0, *, y: int = 0, direction: int = 1) -> dict:
        self.require_capability("world_control")
        return self.rpc("warp", {"zone_id": int(zone_id), "x": int(x), "y": int(y), "z": int(z), "dir": int(direction)})

    def call_script(self, script_id: int) -> dict:
        self.require_capability("world_control")
        return self.rpc("script.call", {"script_id": int(script_id)})

    def party_set(self, slot: int, **spec: Any) -> dict:
        return self.rpc("party.set", {"slot": int(slot), **spec})

    def party_heal(self) -> dict:
        return self.rpc("party.heal")

    def party_clear(self, *, keep_first: bool = True) -> dict:
        return self.rpc("party.clear", {"keep_first": bool(keep_first)})

    def bag_give(self, item_id: int, count: int = 1, *, pocket: str = "items") -> dict:
        return self.rpc("bag.give", {"item_id": int(item_id), "count": int(count), "pocket": pocket})

    def bag_take(self, item_id: int, count: int = 1) -> dict:
        return self.rpc("bag.take", {"item_id": int(item_id), "count": int(count)})

    def bag_clear(self) -> dict:
        return self.rpc("bag.clear")

    def get_flag(self, flag_id: int) -> bool:
        return bool(self.rpc("flag.get", {"flag_id": int(flag_id)})["value"])

    def set_flag(self, flag_id: int, value: bool = True) -> dict:
        return self.rpc("flag.set", {"flag_id": int(flag_id), "value": bool(value)})

    def get_work(self, work_id: int) -> int:
        return int(self.rpc("work.get", {"work_id": int(work_id)})["value"])

    def set_work(self, work_id: int, value: int) -> dict:
        return self.rpc("work.set", {"work_id": int(work_id), "value": int(value)})

    def set_money(self, amount: int) -> dict:
        return self.rpc("money.set", {"amount": int(amount)})

    def set_badges(self, *, count: int | None = None, unova_mask: int | None = None) -> dict:
        p = {"unova_mask": int(unova_mask)} if unova_mask is not None else {"count": int(count or 0)}
        return self.rpc("badges.set", p)

    def set_difficulty(self, difficulty: str | int) -> dict:
        self.require_capability("world_control")
        return self.rpc("difficulty.set", {"difficulty": difficulty})

    def set_season(self, season: int) -> dict:
        self.require_capability("world_control")
        return self.rpc("season.set", {"season": int(season)})

    def seed_rng(self, seed: int) -> dict:
        self.require_capability("rng_control")
        return self.rpc("rng.seed", {"seed": int(seed)})

    def savestate_save(self, name: str = "default") -> dict:
        self.require_capability("savestate")
        return self.rpc("savestate.save", {"name": name})

    def savestate_load(self, name: str = "default") -> dict:
        self.require_capability("savestate")
        return self.rpc("savestate.load", {"name": name})

    # ---- Mock Battle Trigger & Live Battle Hooks ----

    def trigger_battle(self, spec: dict, *, timeout: float = 45.0) -> dict:
        return self.rpc("battle.trigger", spec, timeout=timeout)

    def trigger_trainer_battle(
        self,
        trainer_id: int,
        *,
        trainer_id2: int = 0,
        partner_id: int = 0,
        style: str = "single",
        no_blackout: bool = True,
        player_party: list[dict] | None = None,
        rng_seed: int | None = None,
        weather: int | None = None,
        bg_type: int | None = None,
    ) -> dict:
        p: dict[str, Any] = {
            "mode": "trainer",
            "trainer_id": int(trainer_id),
            "trainer_id2": int(trainer_id2),
            "partner_id": int(partner_id),
            "style": style,
            "no_blackout": bool(no_blackout),
        }
        if player_party:
            p["player_party"] = player_party
        if rng_seed is not None:
            p["rng_seed"] = int(rng_seed)
        if weather is not None:
            p["weather"] = int(weather)
        if bg_type is not None:
            p["bg_type"] = int(bg_type)
        return self.trigger_battle(p)

    def trigger_wild_battle(
        self,
        species: int,
        level: int = 50,
        *,
        form: int = 0,
        ability: int | None = None,
        item: int | None = None,
        moves: list[int] | None = None,
        shiny: bool | None = None,
        nature: int | None = None,
        ivs: int | list[int] | None = None,
        evs: list[int] | None = None,
        species2: int | None = None,
        level2: int | None = None,
        player_party: list[dict] | None = None,
        rng_seed: int | None = None,
        weather: int | None = None,
        bg_type: int | None = None,
    ) -> dict:
        p: dict[str, Any] = {"mode": "wild", "species": int(species), "level": int(level), "form": int(form)}
        if ability is not None:
            p["ability"] = int(ability)
        if item is not None:
            p["item"] = int(item)
        if moves is not None:
            p["moves"] = [int(m) for m in moves]
        if shiny is not None:
            p["shiny"] = bool(shiny)
        if nature is not None:
            p["nature"] = int(nature)
        if ivs is not None:
            p["ivs"] = ivs
        if evs is not None:
            p["evs"] = evs
        if species2 is not None:
            p["species2"] = int(species2)
            p["level2"] = int(level2 or level)
        if player_party:
            p["player_party"] = player_party
        if rng_seed is not None:
            p["rng_seed"] = int(rng_seed)
        if weather is not None:
            p["weather"] = int(weather)
        if bg_type is not None:
            p["bg_type"] = int(bg_type)
        return self.trigger_battle(p)

    def trigger_custom_battle(
        self,
        foe_party: list[dict],
        *,
        player_party: list[dict] | None = None,
        style: str = "single",
        as_trainer: bool = True,
        trainer_id: int = 1,
        ai_flags: int | None = None,
        weather: int | None = None,
        bg_type: int | None = None,
        rng_seed: int | None = None,
    ) -> dict:
        p: dict[str, Any] = {
            "mode": "custom",
            "foe_party": foe_party,
            "style": style,
            "as_trainer": bool(as_trainer),
            "trainer_id": int(trainer_id),
            "no_blackout": True,
        }
        if player_party:
            p["player_party"] = player_party
        if ai_flags is not None:
            p["ai_flags"] = int(ai_flags)
        if weather is not None:
            p["weather"] = int(weather)
        if bg_type is not None:
            p["bg_type"] = int(bg_type)
        if rng_seed is not None:
            p["rng_seed"] = int(rng_seed)
        return self.trigger_battle(p)

    def battle_patch_mon(self, mon_id: int, **fields: Any) -> dict:
        return self.rpc("battle.patch_mon", {"mon_id": int(mon_id), **fields})

    def battle_set_field(self, **fields: Any) -> dict:
        self.require_capability("battle_field")
        self.require_capability("mock_battle")
        return self.rpc("battle.set_field", fields)

    def battle_force_end(self, result: str = "win") -> dict:
        return self.rpc("battle.force_end", {"result": result})


# ---------------------------------------------------------------------------
# Unified Session Launcher (NDS libretro melonDS OR 3DS hidden Azahar)
# ---------------------------------------------------------------------------

_ACTIVE_SESSIONS: set["TestbedSession"] = set()
_SESSION_CLEANUP_REGISTERED = False


def _cleanup_active_sessions() -> None:
    for sess in list(_ACTIVE_SESSIONS):
        try:
            sess.stop()
        except Exception:
            pass


def _ensure_session_cleanup_handlers() -> None:
    global _SESSION_CLEANUP_REGISTERED
    if not _SESSION_CLEANUP_REGISTERED:
        atexit.register(_cleanup_active_sessions)
        _SESSION_CLEANUP_REGISTERED = True
    if threading.current_thread() is threading.main_thread():
        try:
            if signal.getsignal(signal.SIGTERM) is signal.SIG_DFL:
                signal.signal(signal.SIGTERM, lambda signum, _frame: (_ for _ in ()).throw(SystemExit(128 + signum)))
        except (ValueError, OSError):
            pass


class TestbedSession:
    """Launch an isolated headless NDS or 3DS emulator with live WebSocket hooks."""

    def __init__(
        self,
        *,
        platform: str,
        save: str,
        variant: str = "vol2",
        rom: str | None = None,
        target: str = "boundless-b2-debug",
        port: int | None = None,
        boot: str = "continue",
        fast_forward: bool = True,
        window_mode: str = "hidden",
        timeout: float = 35.0,
    ):
        if platform not in ("nds", "3ds"):
            raise ValueError(f"platform must be 'nds' or '3ds', got {platform!r}")
        self.platform = platform
        self.save = save
        self.variant = variant
        self.rom = rom
        self.target = target
        self.port = port or find_free_port()
        self.boot = boot
        self.fast_forward = fast_forward
        self.window_mode = window_mode
        self.timeout = timeout

        self._proc: subprocess.Popen | None = None
        self._azahar_pid: int | None = None
        self._sandbox_ctx: Any = None
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self.runtime_dir: Path | None = None
        self.client: TestbedClient | None = None

    def start(self) -> TestbedClient:
        _ensure_session_cleanup_handlers()
        _ACTIVE_SESSIONS.add(self)
        try:
            if self.platform == "nds":
                return self._start_nds()
            return self._start_3ds()
        except BaseException:
            self.stop()
            raise

    def _resolve_session_save(self, tmpdir: Path) -> tuple[Path, dict]:
        """Resolve a catalog save, filesystem path, or synthetic `'blank'` 1 MiB new-game save."""
        if self.save in ("blank", "new-game"):
            blank_size = replay_harness.SAVE_SIZE_BOUNDLESS
            if self.platform == "3ds":
                tcfg = replay_harness.TARGETS.get(self.target, {})
                blank_size = int(tcfg.get("expected_save_size", replay_harness.SAVE_SIZE_BOUNDLESS))
            blank_path = tmpdir / "blank-new-game.sav"
            blank_path.write_bytes(b"\xFF" * blank_size)
            return blank_path, {
                "id": "blank",
                "file": blank_path.name,
                "size_bytes": blank_size,
                "blank": True,
                "zone_name": "NEW_GAME",
            }
        return replay_harness.resolve_save(self.save)

    def _start_nds(self) -> TestbedClient:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="bw2-nds-sess-")
        tmp = Path(self._tmpdir.name)
        save_path, _ = self._resolve_session_save(tmp)
        ready_file = tmp / "testbed_ready.json"
        cmd = [
            sys.executable,
            str(ROOT / "tools" / "nds" / "nds_testbed_server.py"),
            "--save", str(save_path),
            "--variant", self.variant,
            "--port", str(self.port),
            "--boot", self.boot,
            "--ready-file", str(ready_file),
        ]
        if self.rom:
            cmd.extend(["--rom", self.rom])
        self._proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if ready_file.is_file():
                break
            if self._proc.poll() is not None:
                out = self._proc.stdout.read() if self._proc.stdout else ""
                raise TestbedError(f"NDS testbed server exited early ({self._proc.returncode}):\n{out}")
            time.sleep(0.05)
        if not ready_file.is_file():
            self.stop()
            raise TimeoutError(f"NDS testbed server did not become ready within {self.timeout}s")
        self.client = TestbedClient("127.0.0.1", self.port, timeout=10.0)
        self.client.connect()
        return self.client

    def _start_3ds(self) -> TestbedClient:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="bw2-3ds-sess-")
        tcfg = replay_harness.TARGETS[self.target]
        cxi = replay_harness.ensure_debug_cxi(tcfg) if tcfg["kind"] == "debug-cxi" else tcfg["binary"]
        save_path, save_entry = self._resolve_session_save(Path(self._tmpdir.name))
        profile_rel = str(tcfg["profile_rel"])
        self._sandbox_ctx = run_azahar_test.azahar_sandbox(
            profile_rel=profile_rel,
            window_scale=2,
            keep=False,
        )
        sandbox = self._sandbox_ctx.__enter__()
        replay_dir = sandbox.replay_dir(profile_rel)
        replay_dir.mkdir(parents=True, exist_ok=True)
        self.runtime_dir = replay_dir
        shutil.copy2(save_path, replay_dir / "save.sav")
        if save_entry.get("settings_bin"):
            sidecar = replay_harness.COLLECTION_DIR / save_entry["settings_bin"]
            if sidecar.is_file():
                shutil.copy2(sidecar, replay_dir / "settings.bin")
        (replay_dir / "testbed.txt").write_text(
            f"port={self.port}\nbind=127.0.0.1\nfast_forward={1 if self.fast_forward else 0}\n",
            encoding="utf-8",
        )
        ready_file = replay_dir / "testbed_ready.json"
        self._azahar_ctx = run_azahar_test.launched_azahar(
            cxi,
            window_mode=self.window_mode,
            env=sandbox.env,
        )
        self._azahar_pid = self._azahar_ctx.__enter__()
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if ready_file.is_file():
                break
            time.sleep(0.05)
        if not ready_file.is_file():
            self.stop()
            raise TimeoutError(f"3DS testbed server did not become ready within {self.timeout}s")

        self.client = TestbedClient("127.0.0.1", self.port, timeout=10.0)
        self.client.connect()

        if self.boot != "none":
            self._boot_3ds_into_overworld()
        return self.client

    def _boot_3ds_into_overworld(self) -> None:
        assert self.client is not None
        self.client.set_speed(fast_forward=True)
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            try:
                st = self.client.state(include_bag=False, include_party=False, include_battle=False)
                if st.get("in_overworld"):
                    # Let the overworld screen finish fading in (~0.35s at 4x speed) before returning control.
                    self.client.input_queue([{"frames": 90, "zl": True}], wait_done=True)
                    break
            except TestbedError as exc:
                msg = str(exc)
                if "not ready" not in msg and "timeout waiting for game thread" not in msg:
                    raise
            self.client.input_tap("A", frames=6, gap=24, zl=True, wait_done=True)
            time.sleep(0.05)
        if not self.fast_forward:
            self.client.set_speed(fast_forward=False)

    def stop(self) -> None:
        _ACTIVE_SESSIONS.discard(self)
        if self.client is not None:
            try:
                if self.platform == "nds":
                    self.client.rpc("shutdown", timeout=1.0)
            except Exception:
                pass
            self.client.close()
            self.client = None
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3)
            except Exception:
                self._proc.kill()
            self._proc = None
        if getattr(self, "_azahar_ctx", None) is not None:
            try:
                self._azahar_ctx.__exit__(None, None, None)
            except Exception:
                pass
            self._azahar_ctx = None
            self._azahar_pid = None
        elif self._azahar_pid is not None:
            try:
                run_azahar_test.close_instance(self._azahar_pid)
            except Exception:
                pass
            self._azahar_pid = None
        if self._sandbox_ctx is not None:
            try:
                self._sandbox_ctx.__exit__(None, None, None)
            except Exception:
                pass
            self._sandbox_ctx = None
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None

    def __enter__(self) -> TestbedClient:
        return self.start()

    def __exit__(self, *exc: Any) -> None:
        self.stop()


# ---------------------------------------------------------------------------
# High-Level Mock Battle & Animation Simulator (works identically on NDS & 3DS)
# ---------------------------------------------------------------------------

def simulate_battle(
    client: TestbedClient,
    battle_spec: dict,
    *,
    turns: list[dict] | None = None,
    max_turns: int = 3,
    capture_dir: Path | None = None,
    capture_anim: bool = False,
    timeout: float = 45.0,
) -> dict:
    """Trigger a mock battle and run N scripted turns, returning full telemetry & shots."""
    t0 = time.monotonic()
    shots: list[dict] = []
    turn_log: list[dict] = []

    client.require_capability("mock_battle")
    if capture_anim and client.has_capability("anim_capture"):
        client.arm_anim_capture(every=2, max_frames=20, prefix="move")

    has_battle_field = client.has_capability("battle_field")
    trig = client.trigger_battle(battle_spec)
    # Wait until battle is active (and when battle_field is supported, specifically waiting_for_command)
    client.wait_until(
        lambda s: bool(s.get("in_battle"))
        and (not has_battle_field or bool((s.get("battle") or {}).get("waiting_for_command"))),
        timeout=timeout,
    )
    initial_battle = client.battle_state()
    if capture_dir is not None:
        shots.append(client.screenshot(capture_dir / "00_battle_start.png", label="00_battle_start"))

    planned = turns or [{"move_slot": 0} for _ in range(max_turns)]
    is_double = initial_battle.get("style") == "double" or (
        client.platform == "nds" and len(initial_battle.get("active_ids", [])) == 4
    )

    for idx, action in enumerate(planned):
        pre = client.battle_state()
        # The fight macro cannot answer replacement or escape prompts.
        if not pre.get("in_battle") or pre.get("phase") in {"ending", "switch_end_turn", "switch_mid_turn", "ask_escape"}:
            break
        slot = int(action.get("move_slot", 0))
        mega = bool(action.get("mega", False))
        target = action.get("target")
        seq = battle_driver.fight_move(slot, mega=mega, target=target, double_battle=is_double, zl=True)
        keys = battle_driver.steps_to_keys(seq)
        prev_turn = int(pre.get("turn", 0))
        client.input_macro(keys, zl=True, wait_done=True)

        # Wait for turn to execute and return to next command prompt or battle end
        if has_battle_field:
            client.wait_until(
                lambda s: (not s.get("in_battle"))
                or (s.get("battle") or {}).get("phase") == "ending"
                or (
                    bool((s.get("battle") or {}).get("waiting_for_command"))
                    and int((s.get("battle") or {}).get("turn", 0)) > prev_turn
                ),
                timeout=timeout,
            )
        else:
            client.step(300)

        post = client.battle_state()
        # Locked moves can span several turns before the next command prompt.
        elapsed_turns = None
        if "turn" in pre and "turn" in post and post["turn"] >= prev_turn:
            elapsed_turns = post["turn"] - prev_turn
        turn_log.append({
            "turn_index": idx + 1, "elapsed_turns": elapsed_turns,
            "action": action, "before": pre, "after": post,
        })
        if capture_dir is not None:
            shots.append(
                client.screenshot(capture_dir / f"{idx + 1:02d}_after_turn_{idx + 1}.png", label=f"turn_{idx + 1}")
            )
        if not post.get("in_battle"):
            break

    sheet_path = None
    if capture_dir is not None and shots:
        sheet = testbed.build_contact_sheet(shots, capture_dir / "battle_sheet.png", cols=3)
        sheet_path = str(sheet) if sheet else None

    return {
        "platform": client.platform,
        "trigger": trig,
        "initial_battle": initial_battle,
        "turns": turn_log,
        "final_battle": client.battle_state(),
        "shots": shots,
        "sheet": sheet_path,
        "elapsed_sec": round(time.monotonic() - t0, 2),
    }
