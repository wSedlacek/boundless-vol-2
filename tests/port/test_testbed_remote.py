"""Host unit & contract tests for the live WebSocket testbed & mock battle hooks."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port"), str(ROOT / "tools" / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nds_testbed_server  # noqa: E402
import testbed_client  # noqa: E402

PROTO_C = ROOT / "3ds_port" / "nitro" / "src" / "platform" / "testbed_proto.c"
TESTBED_H_DIR = ROOT / "3ds_port" / "nitro" / "include"


class TestbedProtoCTests(unittest.TestCase):
    def test_c_json_and_button_helpers_under_port_debug(self):
        harness = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <nitro_port_testbed.h>

int main(void) {
    const char *j = "{\"mode\":\"custom\",\"trainer_id\":42,\"seed\":0x1234abcd,"
                    "\"neg\":-17,\"big\":1700000000,\"no_blackout\":true,\"as_trainer\":false,"
                    "\"moves\":[85,58,412,183],\"nested\":{\"a\":1,\"b\":[2,3]}}";
    char s[64], sub[128], elem[32];
    int iv = 0, bv = 0, zl = -1;
    uint32_t uv = 0;
    long long i64 = 0;

    assert(NitroTestbed_JsonGetStr(j, "mode", s, sizeof(s)) && strcmp(s, "custom") == 0);
    assert(NitroTestbed_JsonGetInt(j, "trainer_id", &iv) && iv == 42);
    assert(NitroTestbed_JsonGetInt(j, "neg", &iv) && iv == -17);
    assert(NitroTestbed_JsonGetU32(j, "seed", &uv) && uv == 0x1234abcdu);
    assert(NitroTestbed_JsonGetI64(j, "big", &i64) && i64 == 1700000000LL);
    assert(NitroTestbed_JsonGetBool(j, "no_blackout", &bv) && bv == 1);
    assert(NitroTestbed_JsonGetBool(j, "as_trainer", &bv) && bv == 0);
    assert(!NitroTestbed_JsonGetInt(j, "missing", &iv));

    assert(NitroTestbed_JsonGetSub(j, "moves", sub, sizeof(sub)));
    assert(NitroTestbed_JsonArrayAt(sub, 0, elem, sizeof(elem)) && strcmp(elem, "85") == 0);
    assert(NitroTestbed_JsonArrayAt(sub, 3, elem, sizeof(elem)) && strcmp(elem, "183") == 0);
    assert(!NitroTestbed_JsonArrayAt(sub, 4, elem, sizeof(elem)));

    assert(NitroTestbed_JsonGetSub(j, "nested", sub, sizeof(sub)));
    assert(NitroTestbed_JsonGetInt(sub, "a", &iv) && iv == 1);

    uint16_t mask = NitroTestbed_ParseButtonMask("A+X+ZL", &zl);
    assert(mask == ((1u << 0) | (1u << 10)));
    assert(zl == 1);
    mask = NitroTestbed_ParseButtonMask("[\"UP\",\"B\"]", &zl);
    assert(mask == ((1u << 6) | (1u << 1)));
    assert(zl == -1);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            c_path = Path(td) / "test_proto.c"
            exe = Path(td) / "test_proto"
            c_path.write_text(harness, encoding="utf-8")
            subprocess.run(
                [
                    "cc", "-Wall", "-Wextra", "-Werror", "-std=c99",
                    "-DPORT_DEBUG=1", f"-I{TESTBED_H_DIR}",
                    str(PROTO_C), str(c_path), "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_production_build_compiles_testbed_to_zero_symbols(self):
        stub = r"""
#include <nitro_port_testbed.h>
int main(void) {
    NitroPort_TestbedInit("/tmp");
    NitroPort_TestbedPollGame();
    NitroPort_TestbedEmitEvent("x", "{}");
    NitroPort_TestbedShutdown();
    return NitroPort_TestbedIsActive();
}
"""
        with tempfile.TemporaryDirectory() as td:
            obj = Path(td) / "proto_prod.o"
            subprocess.run(
                [
                    "cc", "-Wall", "-Wextra", "-Werror", "-std=c99",
                    "-DPORT_DEBUG=0", f"-I{TESTBED_H_DIR}",
                    "-c", str(PROTO_C), "-o", str(obj),
                ],
                check=True,
            )
            nm = subprocess.check_output(["nm", str(obj)], text=True)
            self.assertNotIn("NitroTestbed_", nm)
            self.assertNotIn("NitroPort_Testbed", nm)

            c_path = Path(td) / "prod_main.c"
            exe = Path(td) / "prod_main"
            c_path.write_text(stub, encoding="utf-8")
            subprocess.run(
                [
                    "cc", "-Wall", "-Wextra", "-Werror", "-std=c99",
                    "-DPORT_DEBUG=0", f"-I{TESTBED_H_DIR}",
                    str(c_path), "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_production_safety_contracts(self):
        p0001 = (ROOT / "patches" / "port" / "0001-build-and-pak-system.patch").read_text()
        self.assertIn("ifeq ($(PORT_DEBUG),1)", p0001)
        self.assertIn("testbed_3ds.c", p0001)
        self.assertIn("testbed_proto.c", p0001)

        for rel in (
            "3ds_port/nitro/src/platform/testbed_3ds.c",
            "3ds_port/nitro/src/platform/testbed_proto.c",
            "compat/boundless-b2/src/bb2_testbed.c",
        ):
            src = (ROOT / rel).read_text()
            self.assertIn("#if defined(PORT_DEBUG) && PORT_DEBUG", src, f"{rel} missing PORT_DEBUG guard")


class TestbedWsLoopbackTests(unittest.TestCase):
    def test_websocket_rpc_and_events_roundtrip(self):
        """Verify pure-stdlib RFC 6455 WebSocket client <-> server framing, RPCs, and events."""
        port_box: list[int] = []
        ready_evt = threading.Event()
        stop_evt = threading.Event()
        received_rpcs: list[tuple[str, dict]] = []

        def server_fn() -> None:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("127.0.0.1", 0))
                srv.listen(2)
                srv.settimeout(3.0)
                port = srv.getsockname()[1]
                port_box.append(port)
                ready_evt.set()
                conn, _ = srv.accept()
                with conn:
                    req = b""
                    while b"\r\n\r\n" not in req:
                        req += conn.recv(4096)
                    headers = {}
                    for ln in req.decode().split("\r\n")[1:]:
                        if ":" in ln:
                            k, v = ln.split(":", 1)
                            headers[k.strip().lower()] = v.strip()
                    accept = nds_testbed_server._ws_accept(headers["sec-websocket-key"])
                    conn.sendall(
                        (
                            "HTTP/1.1 101 Switching Protocols\r\n"
                            "Upgrade: websocket\r\n"
                            "Connection: Upgrade\r\n"
                            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
                        ).encode("ascii")
                    )
                    hello = json.dumps({
                        "type": "hello",
                        "protocol": 3,
                        "platform": "3ds",
                        "port": port,
                        "frame": 10,
                        "capabilities": ["snapshot", "events", "location", "battle_live", "battle_field", "rpc", "mock_battle"],
                    }).encode()
                    conn.sendall(nds_testbed_server._ws_encode_frame(0x1, hello))

                    rx = bytearray()
                    conn.settimeout(0.5)
                    while not stop_evt.is_set():
                        try:
                            chunk = conn.recv(4096)
                            if not chunk:
                                break
                            rx.extend(chunk)
                        except socket.timeout:
                            continue
                        while True:
                            dec = nds_testbed_server._ws_try_decode(rx)
                            if dec is None:
                                break
                            op, payload = dec
                            if op == 0x8:
                                return
                            if op != 0x1:
                                continue
                            msg = json.loads(payload.decode())
                            method = msg["method"]
                            params = msg.get("params", {})
                            received_rpcs.append((method, params))
                            if method == "battle.trigger":
                                # Emit an interleaved event before sending response!
                                evt = json.dumps({
                                    "type": "event",
                                    "seq": 1,
                                    "frame": 42,
                                    "event": "battle_prompt",
                                    "data": {"waiting": True, "phase": "select_action"},
                                }).encode()
                                conn.sendall(nds_testbed_server._ws_encode_frame(0x1, evt))
                                resp = {"type": "response", "id": msg["id"], "ok": True, "result": {"queued": True}}
                            elif method == "bad.cmd":
                                resp = {"type": "response", "id": msg["id"], "ok": False, "error": "nope"}
                            else:
                                resp = {"type": "response", "id": msg["id"], "ok": True, "result": {"echo": method}}
                            conn.sendall(nds_testbed_server._ws_encode_frame(0x1, json.dumps(resp).encode()))

        t = threading.Thread(target=server_fn, daemon=True)
        t.start()
        self.assertTrue(ready_evt.wait(2.0), "test WebSocket server did not bind in time")
        port = port_box[0]
        try:
            with testbed_client.TestbedClient("127.0.0.1", port, timeout=3.0) as cl:
                self.assertEqual(cl.platform, "3ds")
                self.assertEqual(cl.protocol, 3)
                self.assertTrue(cl.has_capability("mock_battle"))
                self.assertTrue(cl.has_capability("battle_field"))
                self.assertFalse(cl.has_capability("savestate"))
                cl.require_capability("mock_battle")
                with self.assertRaises(testbed_client.TestbedError):
                    cl.require_capability("savestate")
                res = cl.trigger_wild_battle(species=448, level=60, moves=[396, 245, 370, 418])
                self.assertTrue(res["queued"])
                self.assertEqual(len(cl.events), 1)
                self.assertEqual(cl.events[0]["event"], "battle_prompt")
                with self.assertRaises(testbed_client.TestbedError):
                    cl.rpc("bad.cmd")
        finally:
            stop_evt.set()
            t.join(timeout=2.0)
        self.assertEqual(received_rpcs[0][0], "battle.trigger")
        self.assertEqual(received_rpcs[0][1]["species"], 448)
        self.assertEqual(received_rpcs[0][1]["level"], 60)

    def test_livesync_v3_debug_capabilities_excluded_in_release_build(self):
        livesync_proto_c = ROOT / "3ds_port/nitro/src/platform/livesync_proto.c"
        inc_dir = ROOT / "3ds_port/nitro/include"
        with tempfile.TemporaryDirectory() as td:
            rel_obj = Path(td) / "livesync_proto_release.o"
            subprocess.run(
                ["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-DPORT_DEBUG=0",
                 f"-I{inc_dir}", "-c", str(livesync_proto_c), "-o", str(rel_obj)],
                check=True,
            )
            rel_bytes = rel_obj.read_bytes()
            for forbidden in (
                b"clock_override", b"rng_control", b"state_mutate",
                b"world_control", b"mock_battle", b"frame_control", b"anim_capture",
            ):
                self.assertNotIn(forbidden, rel_bytes, f"debug capability {forbidden!r} leaked into release livesync_proto.o")

            dbg_driver = Path(td) / "dbg_caps.c"
            dbg_driver.write_text(
                '#include <stdio.h>\n#include <nitro_port_livesync.h>\n'
                'int main(void) { char buf[512]; NitroLiveSync_FormatCapabilitiesJson(buf, sizeof(buf), '
                'NITRO_LS_CAPS_TESTBED_3DS); puts(buf); return 0; }\n',
                encoding="utf-8",
            )
            dbg_bin = Path(td) / "dbg_caps"
            subprocess.run(
                ["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-DPORT_DEBUG=1",
                 f"-I{inc_dir}", str(livesync_proto_c), str(dbg_driver), "-o", str(dbg_bin)],
                check=True,
            )
            out = subprocess.check_output([str(dbg_bin)], text=True).strip()
            caps = json.loads(out)
            for expected in (
                "snapshot", "events", "location", "battle_live", "battle_field",
                "rpc", "input", "frame_control", "clock_override", "rng_control",
                "state_mutate", "world_control", "mock_battle", "screenshot", "anim_capture",
            ):
                self.assertIn(expected, caps)
            # Testbed 3DS port must NOT falsely advertise LiveSync-only companion services
            for livesync_only in ("boxes", "save_export", "otel", "linkroom", "time_sync", "player_position", "lan_tls"):
                self.assertNotIn(livesync_only, caps)

    def test_cli_help_for_live_and_battle_subcommands(self):
        for subcmd in (("live", "--help"), ("battle", "--help")):
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "testbed.py"), *subcmd],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
