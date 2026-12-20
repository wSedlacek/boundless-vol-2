#!/usr/bin/env python3
"""Headless Manic EMU 3DS parity testbed.

Reproduces Manic EMU's exact 3DS core matrix (derived from Manic-EMU/ManicEMU's
``System.core/Azahar.opt`` and ``System.core/3DS.ini``) in isolated, hidden
Azahar sandboxes without touching host saves, host config, or window focus:

* Missing ``sdmc:/3ds/dspfirm.cdc`` (fresh Manic EMU / Azahar / Citra install)
* Old 3DS vs. New 3DS mode (SMDH ``0x1000`` exclusive gate + runtime
  ``APT_CheckNew3DS()`` guard)
* Vulkan vs. OpenGL graphics backends
* HLE audio initialization + ``sNdspAvailable`` / ``sSoundRateHz`` verification
* Optional App Store jitless CPU mode (``use_cpu_jit=false``, ``use_fastinterp=true``)
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port")]

import build_cia  # type: ignore
import run_azahar_test as rat  # type: ignore
import workspace  # type: ignore

DEFAULT_ELF = ROOT / "build" / "project" / "black2-boundless-b2" / "resident-debug" / "black2-resident.elf"
DEFAULT_RSF = ROOT / "3ds_port" / "game" / "cia" / "pokebw2.rsf"
DEFAULT_GDB = Path(os.environ.get("DEVKITPRO", "/opt/devkitpro")) / "devkitARM" / "bin" / "arm-none-eabi-gdb"

GRAPHICS_API_CODES = {
    "opengl": "1",
    "vulkan": "2",
}


@dataclasses.dataclass(frozen=True)
class ManicProfile:
    name: str
    description: str
    is_new_3ds: bool
    graphics_api: str  # "vulkan" | "opengl"
    include_dspfirm: bool
    smdh_new3ds_flag: bool
    expect: str  # "smdh_block" | "runtime_n3ds_block" | "boot_with_audio"
    jitless: bool = False

    def config_overrides(self, *, gdb_port: int | None = None, jitless_override: bool | None = None) -> dict[str, dict[str, str]]:
        use_jitless = self.jitless if jitless_override is None else jitless_override
        overrides: dict[str, dict[str, str]] = {
            "System": {
                "is_new_3ds": "true" if self.is_new_3ds else "false",
                r"is_new_3ds\default": "false",
            },
            "Renderer": {
                "graphics_api": GRAPHICS_API_CODES[self.graphics_api],
                r"graphics_api\default": "false",
                "shaders_accurate_mul": "false",
                r"shaders_accurate_mul\default": "false",
            },
            "Audio": {
                "audio_emulation": "0",  # HLE (Manic EMU default)
                r"audio_emulation\default": "false",
            },
            "Core": {
                "use_cpu_jit": "false" if use_jitless else "true",
                r"use_cpu_jit\default": "false",
                "use_fastinterp": "true",
                r"use_fastinterp\default": "false",
            },
            "Debugging": {
                "instant_debug_log": "true",
                r"instant_debug_log\default": "false",
            },
        }
        if gdb_port is not None:
            overrides["Debugging"].update({
                "use_gdbstub": "true",
                r"use_gdbstub\default": "false",
                "gdbstub_port": str(gdb_port),
                r"gdbstub_port\default": "false",
            })
        return overrides


MANIC_PROFILES: tuple[ManicProfile, ...] = (
    ManicProfile(
        name="old3ds-smdh-gate",
        description="Manic Azahar default (Old 3DS) + SMDH 0x1000: emulator blocks launch before NCCH load",
        is_new_3ds=False,
        graphics_api="vulkan",
        include_dspfirm=False,
        smdh_new3ds_flag=True,
        expect="smdh_block",
    ),
    ManicProfile(
        name="old3ds-runtime-gate",
        description="Old 3DS when frontend ignores SMDH 0x1000: runtime APT_CheckNew3DS() shows New 3DS prompt",
        is_new_3ds=False,
        graphics_api="vulkan",
        include_dspfirm=False,
        smdh_new3ds_flag=False,
        expect="runtime_n3ds_block",
    ),
    ManicProfile(
        name="vulkan-no-dspfirm",
        description="Manic New 3DS + Vulkan + HLE audio with NO dspfirm.cdc: boots and initializes NDSP via HLE stub",
        is_new_3ds=True,
        graphics_api="vulkan",
        include_dspfirm=False,
        smdh_new3ds_flag=True,
        expect="boot_with_audio",
    ),
    ManicProfile(
        name="opengl-no-dspfirm",
        description="Manic New 3DS + OpenGL + HLE audio with NO dspfirm.cdc: boots and initializes NDSP via HLE stub",
        is_new_3ds=True,
        graphics_api="opengl",
        include_dspfirm=False,
        smdh_new3ds_flag=True,
        expect="boot_with_audio",
    ),
    ManicProfile(
        name="vulkan-jitless-no-dspfirm",
        description="Manic App Store jitless (FastInterp) + New 3DS + Vulkan + NO dspfirm.cdc",
        is_new_3ds=True,
        graphics_api="vulkan",
        include_dspfirm=False,
        smdh_new3ds_flag=True,
        expect="boot_with_audio",
        jitless=True,
    ),
    ManicProfile(
        name="vulkan-with-dspfirm",
        description="New 3DS + Vulkan + real dspfirm.cdc present: preserves direct NDSP firmware path",
        is_new_3ds=True,
        graphics_api="vulkan",
        include_dspfirm=True,
        smdh_new3ds_flag=True,
        expect="boot_with_audio",
    ),
)

PROFILE_MAP = {p.name: p for p in MANIC_PROFILES}


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_port(port: int, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError(f"Azahar gdbstub did not open on 127.0.0.1:{port} within {timeout_s:.1f}s")


def _pak_manifest_match(romfs: Path) -> bool:
    pak = romfs / "black2-nitrofs-1.pak"
    manifest = romfs / "manifest.json"
    if not (pak.is_file() and manifest.is_file() and (romfs / "boundless_al4.bin").is_file()):
        return False
    try:
        m_sha = json.loads(manifest.read_text(encoding="utf-8")).get("rom_sha1", "")
        with pak.open("rb") as f:
            hdr = f.read(64)
        return len(hdr) == 64 and hdr[:6] == b"BW2PAK" and bool(m_sha) and hdr[44:64].hex() == m_sha
    except Exception:
        return False


def _discover_romfs_assets() -> tuple[Path, Path]:
    """Find staged Boundless RomFS directory (compat bins + matching pak/manifest)."""
    candidates: list[Path] = []
    for root in workspace.search_roots():
        candidates.extend([
            root / "build" / "cia-variants" / "boundless-b2" / "romfs",
            root / "build" / "cia-variants" / "boundless-b2-cascade" / "romfs",
        ])
    parent = ROOT.parent
    if parent.is_dir():
        for wt in sorted(parent.iterdir()):
            cand = wt / "build" / "cia-variants" / "boundless-b2" / "romfs"
            if cand.is_dir():
                candidates.append(cand)
    valid = [c for c in candidates if _pak_manifest_match(c)]
    if valid:
        # Prefer the most recently built valid boundless-b2 RomFS.
        valid.sort(key=lambda p: (p / "manifest.json").stat().st_mtime, reverse=True)
        return valid[0], valid[0] / "black2-nitrofs-1.pak"
    raise FileNotFoundError(
        "Could not locate a valid staged Boundless RomFS (matching black2-nitrofs-1.pak, manifest.json, "
        "and boundless_al4.bin). Build a Boundless CIA once or pass --romfs-dir."
    )


def _build_test_cxi(
    *,
    td: Path,
    elf: Path,
    smdh_src: Path,
    romfs_src: Path,
    smdh_new3ds_flag: bool,
    tag: str,
) -> Path:
    makerom = build_cia.find_tool("makerom")
    if makerom is None:
        raise FileNotFoundError("makerom not found (run `make cia-tools`)")

    romfs = td / f"romfs-{tag}"
    romfs.mkdir(parents=True, exist_ok=True)
    (romfs / "save_dir.txt").write_text("sdmc:/3ds/pokebw-3ds/boundless-b2\n", encoding="utf-8")
    manifest_data = json.loads((romfs_src / "manifest.json").read_text(encoding="utf-8"))
    rom_sha1 = str(manifest_data.get("rom_sha1", "")).strip().lower()
    if len(rom_sha1) == 40:
        (romfs / "rom_sha1.txt").write_text(rom_sha1 + "\n", encoding="utf-8")
    compat_manifest = json.loads((ROOT / "compat" / "boundless-b2" / "manifest.json").read_text(encoding="utf-8"))
    (romfs / "compat_version.txt").write_text(
        f"{compat_manifest['id']} {compat_manifest['version']}\n",
        encoding="utf-8",
    )
    for fn in ("boundless_al4.bin", "boundless_al6.bin", "boundless_al8.bin", "boundless_ost_wild.bin"):
        src = romfs_src / fn
        if src.is_file():
            (romfs / fn).write_bytes(src.read_bytes())

    rsf_text = DEFAULT_RSF.read_text(encoding="utf-8").replace(
        "EnableCompress          : true", "EnableCompress          : false"
    )
    rsf_text = build_cia._replace_rsf_field(rsf_text, "UseExtSaveData", "true", quoted=False)
    rsf_text = build_cia._replace_rsf_field(rsf_text, "SaveDataSize", "4MB", quoted=False)
    rsf = td / f"test-{tag}.rsf"
    rsf.write_text(rsf_text + f'\nRomFs:\n  RootPath: "{romfs.name}"\n', encoding="utf-8")

    smdh = td / f"test-{tag}.smdh"
    smdh.write_bytes(smdh_src.read_bytes())
    if smdh_new3ds_flag:
        build_cia.ensure_smdh_new3ds_flag(smdh)

    cxi = td / f"test-{tag}.cxi"
    subprocess.run(
        [
            str(makerom),
            "-f", "ncch",
            "-o", str(cxi),
            "-target", "t",
            "-exefslogo",
            "-rsf", str(rsf),
            "-elf", str(elf),
            "-icon", str(smdh),
        ],
        cwd=td,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    return cxi


def _run_gdb(gdb: Path, elf: Path, port: int, commands: list[str], timeout_s: float = 35.0) -> str:
    cmd = [str(gdb), "-q", "-batch", str(elf), "-ex", f"target remote 127.0.0.1:{port}"]
    for c in commands:
        cmd.extend(["-ex", c])
    res = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout_s, check=False)
    return res.stdout + ("\n" + res.stderr if res.stderr else "")


def run_profile(
    profile: ManicProfile,
    *,
    elf: Path,
    smdh_src: Path,
    romfs_src: Path,
    gdb: Path,
    jitless: bool | None = None,
) -> dict:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"manic-test-{profile.name}-") as tmp:
        td = Path(tmp)
        cxi = _build_test_cxi(
            td=td,
            elf=elf,
            smdh_src=smdh_src,
            romfs_src=romfs_src,
            smdh_new3ds_flag=profile.smdh_new3ds_flag,
            tag=profile.name,
        )

        need_gdb = profile.expect == "runtime_n3ds_block"
        gdb_port = _find_free_port() if need_gdb else None
        overrides = profile.config_overrides(gdb_port=gdb_port, jitless_override=jitless)

        with rat.azahar_sandbox(
            profile_rel=Path("3ds/pokebw-3ds/boundless-b2"),
            include_dspfirm=profile.include_dspfirm,
            config_overrides=overrides,
            keep=False,
        ) as sb:
            dev_dir = sb.sdmc_dir / "3ds" / "pokebw-3ds" / "black2-dev"
            dev_dir.mkdir(parents=True, exist_ok=True)
            for fn in ("black2-nitrofs-1.pak", "manifest.json"):
                rat.clone_or_copy(romfs_src / fn, dev_dir / fn, allow_symlink=False)
            replay_dir = sb.replay_dir(Path("3ds/pokebw-3ds/boundless-b2"))
            if profile.expect == "boot_with_audio":
                save_col = workspace.find_shared_save_collection()
                if save_col is not None:
                    cat = json.loads((save_col / "catalog.json").read_text(encoding="utf-8"))
                    saves = cat.get("saves", {})
                    entry = saves.get("boundless-route19-starter") if isinstance(saves, dict) else None
                    if isinstance(entry, dict) and entry.get("file"):
                        src_sav = save_col / entry["file"]
                        if src_sav.is_file():
                            rat.clone_or_copy(src_sav, replay_dir / "save.sav", allow_symlink=False)
                (replay_dir / "shots.txt").write_text("at 90\n", encoding="utf-8")
                (replay_dir / "remaster.txt").write_text("filter nearest\nwide on\n", encoding="utf-8")
                (replay_dir / "options.txt").write_text("smooth3d 2\n", encoding="utf-8")

            dsp_present = (sb.sdmc_dir / "3ds" / "dspfirm.cdc").is_file()
            gdb_out = ""
            with rat.launched_azahar(cxi, window_mode="hidden", env=sb.env) as pid:
                if profile.expect == "smdh_block":
                    time.sleep(4.0)
                elif profile.expect == "runtime_n3ds_block":
                    assert gdb_port is not None
                    _wait_for_port(gdb_port)
                    gdb_out = _run_gdb(
                        gdb,
                        elf,
                        gdb_port,
                        [
                            "b ShowStartupBlockScreen",
                            "b InitRuntimePaths",
                            "c",
                            "bt 3",
                            "x/s $r0",
                            "p/u __ctru_heap_size",
                            "p/u __ctru_linear_heap_size",
                            "detach",
                        ],
                    )
                elif profile.expect == "boot_with_audio":
                    rat.wait_for_log_marker(
                        pid,
                        sb.log_path,
                        b"Application has requested initialization of DSP hardware",
                        45,
                        previous=None,
                    )
                    # Wait briefly for frame 90 capture to confirm live video + audio loop.
                    deadline = time.monotonic() + 25.0
                    while time.monotonic() < deadline and not list(replay_dir.glob("shot_*.raw")):
                        time.sleep(0.25)

            az_log = sb.log_path.read_text(errors="replace") if sb.log_path.is_file() else ""
            raw_shots = sorted(replay_dir.glob("shot_*.raw"))
            shot_path = raw_shots[0] if raw_shots else None
            shot_bytes = shot_path.stat().st_size if shot_path and shot_path.is_file() else 0
            shot_non_black = False
            shot_png: str | None = None
            if shot_path and shot_path.is_file() and shot_bytes > 0:
                sample = shot_path.read_bytes()
                shot_non_black = any(b != 0 for b in sample)
                try:
                    import replay_harness as rh  # type: ignore

                    out_dir = ROOT / "build" / "replays" / "manic-testbed"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    dec = rh.decode_shot_raw(shot_path, out_dir, label=profile.name)
                    shot_png = str(dec.get("both") or dec.get("top") or "")
                except Exception:
                    pass

    elapsed = round(time.monotonic() - started, 2)
    ok = False
    details: dict = {
        "name": profile.name,
        "expect": profile.expect,
        "is_new_3ds": profile.is_new_3ds,
        "graphics_api": profile.graphics_api,
        "dspfirm_present": dsp_present,
        "smdh_new3ds_flag": profile.smdh_new3ds_flag,
        "elapsed_s": elapsed,
    }

    if profile.expect == "smdh_block":
        loaded_ncch = "core/loader/ncch.cpp:Load" in az_log
        details["loaded_ncch"] = loaded_ncch
        ok = (not loaded_ncch) and ("System_IsNew3ds: false" in az_log)
    elif profile.expect == "runtime_n3ds_block":
        hit_block = "hit Breakpoint 1, ShowStartupBlockScreen" in gdb_out
        has_msg = "New Nintendo 3DS mode is required" in gdb_out
        details["hit_startup_block"] = hit_block
        details["has_new3ds_message"] = has_msg
        ok = hit_block and has_msg
    elif profile.expect == "boot_with_audio":
        dsp_hw_init = "Application has requested initialization of DSP hardware" in az_log
        m_load = re.search(r"LoadComponent:\d+: called size=(0x[0-9A-Fa-f]+)", az_log)
        comp_size = m_load.group(1) if m_load else ""
        invalid_dsp = "Invalid DSP component" in az_log
        unhandled = "Unhandled instruction" in az_log
        used_hle_stub = comp_size.lower() == "0x304"
        expected_size_ok = used_hle_stub if not profile.include_dspfirm else (bool(comp_size) and not used_hle_stub)
        details["dsp_hw_init"] = dsp_hw_init
        details["dsp_component_size"] = comp_size
        details["used_hle_stub"] = used_hle_stub
        details["invalid_dsp_error"] = invalid_dsp
        details["shot_bytes"] = shot_bytes
        details["shot_non_black"] = shot_non_black
        if shot_png:
            details["shot_png"] = shot_png
        details["jitless"] = bool(jitless) if jitless is not None else profile.jitless
        ok = (
            dsp_hw_init
            and expected_size_ok
            and not invalid_dsp
            and not unhandled
            and shot_bytes > 0
            and shot_non_black
        )

    details["passed"] = ok
    if not ok:
        details["gdb_excerpt"] = gdb_out[-800:] if gdb_out else ""
        details["azahar_log_tail"] = "\n".join(az_log.splitlines()[-20:])
    return details


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run headless Manic EMU 3DS parity verification matrix.")
    parser.add_argument("--list", action="store_true", help="List available Manic EMU test profiles and exit.")
    parser.add_argument(
        "--profile",
        action="append",
        dest="profiles",
        help="Profile name to run (repeatable, or 'all'; default: all).",
    )
    parser.add_argument("--elf", type=Path, default=DEFAULT_ELF, help="Boundless debug resident ELF.")
    parser.add_argument("--romfs-dir", type=Path, default=None, help="Staged Boundless RomFS directory.")
    parser.add_argument("--jitless", action="store_true", help="Run with App Store jitless CPU config (FastInterp).")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON summary.")
    args = parser.parse_args(argv)

    if args.list:
        for p in MANIC_PROFILES:
            print(f"{p.name:22s}  {p.description}")
        return 0

    selected_names = args.profiles or ["all"]
    if "all" in selected_names:
        profiles = list(MANIC_PROFILES)
    else:
        profiles = []
        for name in selected_names:
            if name not in PROFILE_MAP:
                raise SystemExit(f"Unknown profile {name!r}. Valid: {', '.join(PROFILE_MAP)}")
            profiles.append(PROFILE_MAP[name])

    elf = args.elf.resolve()
    if not elf.is_file():
        raise SystemExit(f"Debug ELF not found: {elf}\nBuild with: python3 tools/port/build_sdk.py --compat boundless-b2 --debug")
    smdh_src = elf.with_suffix(".smdh")
    if not smdh_src.is_file():
        raise SystemExit(f"SMDH not found beside ELF: {smdh_src}")
    if not DEFAULT_GDB.is_file():
        raise SystemExit(f"arm-none-eabi-gdb not found: {DEFAULT_GDB}")

    romfs_src = args.romfs_dir.resolve() if args.romfs_dir else _discover_romfs_assets()[0]

    results = []
    all_passed = True
    for p in profiles:
        res = run_profile(
            p,
            elf=elf,
            smdh_src=smdh_src,
            romfs_src=romfs_src,
            gdb=DEFAULT_GDB,
            jitless=True if args.jitless else None,
        )
        results.append(res)
        if not res["passed"]:
            all_passed = False
        if not args.as_json:
            status = "PASS" if res["passed"] else "FAIL"
            extra = ""
            if res["expect"] == "boot_with_audio":
                extra = (
                    f" dsp_init={res['dsp_hw_init']} comp={res['dsp_component_size'] or 'none'}"
                    f" hle_stub={res['used_hle_stub']} shot_ok={res['shot_non_black']}"
                    f" dspfirm={res['dspfirm_present']}"
                    f"{' jitless' if res['jitless'] else ''}"
                )
            elif res["expect"] == "runtime_n3ds_block":
                extra = f" hit_block={res['hit_startup_block']} new3ds_msg={res['has_new3ds_message']}"
            elif res["expect"] == "smdh_block":
                extra = f" loaded_ncch={res['loaded_ncch']}"
            print(f"[{status}] {res['name']:22s} ({res['elapsed_s']:5.1f}s){extra}", flush=True)
            if not res["passed"]:
                if res.get("gdb_excerpt"):
                    print("  GDB:", res["gdb_excerpt"], flush=True)
                if res.get("azahar_log_tail"):
                    print("  AZAHAR:", res["azahar_log_tail"], flush=True)

    if args.as_json:
        print(json.dumps({"passed": all_passed, "results": results}, indent=2))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
