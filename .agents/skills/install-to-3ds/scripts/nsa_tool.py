#!/usr/bin/env python3
"""Helper CLI for 3DS NSA (Network SD Access): info, list, pull files, and wireless CIA install."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import socket
import socketserver
import sys
import threading
import time
import urllib.parse
import urllib.request


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def detect_local_ip(target_host: str) -> str:
    host_only = target_host.split(":", 1)[0]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((host_only, 8080))
        return sock.getsockname()[0]


def nsa_request(
    host: str,
    endpoint: str,
    *,
    pin: str = "",
    method: str = "GET",
    body: bytes | None = None,
    content_type: str | None = None,
    timeout: int = 30,
) -> bytes:
    url = f"http://{host}{endpoint}"
    headers = {"X-Pin": pin}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def cmd_info(args: argparse.Namespace) -> int:
    raw = nsa_request(args.host, "/api/info", pin=args.pin)
    print(json.dumps(json.loads(raw.decode("utf-8")), indent=2))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    q = urllib.parse.quote(args.remote_path, safe="/")
    raw = nsa_request(args.host, f"/api/list?path={q}", pin=args.pin)
    print(json.dumps(json.loads(raw.decode("utf-8")), indent=2))
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    q = urllib.parse.quote(args.remote_path, safe="/")
    data = nsa_request(args.host, f"/api/file?path={q}", pin=args.pin, timeout=120)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"Pulled {args.remote_path} -> {out} ({len(data):,} bytes)")
    return 0


def _check_cia_banner_freshness(cia_path: Path, *, allow_stale: bool) -> None:
    report_path = cia_path.parent / "report.json"
    if not report_path.is_file():
        return
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    banner = report.get("banner")
    if not isinstance(banner, dict):
        return
    if banner.get("banner_mode") != "3d":
        return

    bnr_path = cia_path.parent / f"{cia_path.stem}.bnr"
    reason: str | None = None
    repo_root = Path(__file__).resolve().parents[4]
    tools_dir = repo_root / "tools" / "port"
    if (tools_dir / "build_cia.py").is_file():
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        try:
            import build_cia

            reason = build_cia.banner_staleness_reason(report, bnr_path)
        except Exception:
            reason = None
    if reason is None and (not banner.get("title_source") or not banner.get("chime_source")):
        reason = "legacy 3D banner missing ROM title logo / title chime metadata"

    if reason:
        msg = (
            f"Stale 3D banner in {cia_path.name}: {reason}.\n"
            f"Run: python3 tools/port/build_cia.py --repackage {cia_path.parent}\n"
            "Or pass --allow-stale-banner to install anyway."
        )
        if not allow_stale:
            sys.exit(f"ERROR: {msg}")
        print(f"WARNING: {msg}", file=sys.stderr, flush=True)
    else:
        print(
            f"Verified 3D banner: title={banner.get('title_source')} "
            f"chime={banner.get('chime_source')}@{banner.get('chime_rate_hz')}Hz "
            f"backdrop={banner.get('backdrop')} bnr={str(report.get('banner_sha256', ''))[:12]}",
            flush=True,
        )


def cmd_install(args: argparse.Namespace) -> int:
    cia_path = Path(args.cia).resolve()
    if not cia_path.is_file():
        sys.exit(f"CIA file not found: {cia_path}")

    _check_cia_banner_freshness(cia_path, allow_stale=args.allow_stale_banner)

    local_ip = args.local_ip or detect_local_ip(args.host)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(cia_path.parent))
    server = ThreadedHTTPServer(("0.0.0.0", args.port), handler)
    actual_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    cia_url = f"http://{local_ip}:{actual_port}/{urllib.parse.quote(cia_path.name)}"
    print(f"Serving {cia_path.name} ({cia_path.stat().st_size:,} bytes) at {cia_url}", flush=True)

    try:
        before = json.loads(nsa_request(args.host, "/api/queue", pin=args.pin).decode("utf-8"))
        before_items = before.get("items") or before.get("queue") or []
        before_ids = {it.get("id") for it in before_items if isinstance(it, dict)}

        resp = nsa_request(
            args.host,
            "/api/queue/add",
            pin=args.pin,
            method="POST",
            body=(cia_url + "\n").encode("utf-8"),
            content_type="text/plain",
        )
        print("Enqueued:", resp.decode("utf-8", errors="replace").strip(), flush=True)

        last_summary = ""
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            time.sleep(args.poll_interval)
            try:
                q = json.loads(nsa_request(args.host, "/api/queue", pin=args.pin, timeout=15).decode("utf-8"))
            except Exception as exc:
                print(f"Poll warning: {exc}", flush=True)
                continue
            items = q.get("items") or q.get("queue") or []
            new_items = [it for it in items if isinstance(it, dict) and it.get("id") not in before_ids]
            target = new_items[-1] if new_items else (items[-1] if items else None)
            if not isinstance(target, dict):
                continue
            status = str(target.get("status") or target.get("state") or "")
            progress = target.get("progress")
            summary = f"status={status} progress={progress} error={target.get('error')}"
            if summary != last_summary:
                print(summary, flush=True)
                last_summary = summary
            lower = status.lower()
            if lower in ("done", "completed", "complete", "installed", "success"):
                print("3DS CIA install completed successfully.", flush=True)
                print(
                    "Note: if the 3DS HOME Menu still shows a cached older banner/sound for this Title ID, "
                    "delete the title in System Settings -> Data Management (saves on sdmc:/3ds/pokebw-3ds/ "
                    "are untouched) and reinstall.",
                    flush=True,
                )
                return 0
            if lower in ("error", "failed", "canceled", "cancelled"):
                print(f"3DS CIA install failed: {json.dumps(target)}", file=sys.stderr, flush=True)
                return 1
        print(f"Timed out after {args.timeout}s waiting for NSA install.", file=sys.stderr, flush=True)
        return 1
    finally:
        server.shutdown()
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--host", default=os.environ.get("NSA_HOST", "10.0.0.46:8080"),
                       help="3DS NSA host:port (or set NSA_HOST env var)")
        p.add_argument("--pin", default=os.environ.get("NSA_PIN", ""),
                       help="NSA PIN header value (default empty string)")

    p_info = sub.add_parser("info", help="Fetch 3DS NSA system info")
    add_common(p_info)
    p_info.set_defaults(func=cmd_info)

    p_list = sub.add_parser("list", help="List a directory on the 3DS SD card")
    p_list.add_argument("remote_path", help="Remote SD path, e.g. /3ds/pokebw-3ds/boundless-b2")
    add_common(p_list)
    p_list.set_defaults(func=cmd_list)

    p_pull = sub.add_parser("pull", help="Download a file (log/save/options) from the 3DS SD card")
    p_pull.add_argument("remote_path", help="Remote SD path, e.g. /3ds/pokebw-3ds/boundless-b2/log.txt")
    p_pull.add_argument("output", help="Local destination path (keep under ignored build/)")
    add_common(p_pull)
    p_pull.set_defaults(func=cmd_pull)

    p_inst = sub.add_parser("install", help="Serve a local .cia and install it on the 3DS via NSA")
    p_inst.add_argument("cia", help="Path to the .cia file to install")
    p_inst.add_argument("--local-ip", help="Override local LAN IP served to the 3DS")
    p_inst.add_argument("--port", type=int, default=0, help="Local HTTP port (0 = ephemeral)")
    p_inst.add_argument("--poll-interval", type=int, default=5, help="Seconds between queue polls")
    p_inst.add_argument("--timeout", type=int, default=900, help="Install timeout in seconds")
    p_inst.add_argument(
        "--allow-stale-banner",
        action="store_true",
        help="Install even if sibling report.json shows a stale/legacy 3D banner",
    )
    add_common(p_inst)
    p_inst.set_defaults(func=cmd_install)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
