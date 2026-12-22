#!/usr/bin/env python3
"""Run an Azahar replay or oracle until its log marker, then close project test instances."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import ctypes
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build'
APP = Path('/Applications/Azahar.app')
EXECUTABLE = APP / 'Contents/MacOS/azahar'
AZAHAR_USER_DIR = Path.home() / 'Library/Application Support/Azahar'
AZAHAR_CONFIG = AZAHAR_USER_DIR / 'config/qt-config.ini'
AZAHAR_SDMC = AZAHAR_USER_DIR / 'sdmc'
SANDBOX_ROOT = BUILD / 'replays' / '.sandboxes'
GLOBAL_LEGACY_LOCK = Path(tempfile.gettempdir()) / f'pokebw-3ds-azahar-global-{os.getuid()}.lock'

WINDOW_MODES = ('hidden', 'background', 'visible')
DEFAULT_WINDOW_MODE = 'hidden'

# Native 3DS stacked dual-screen geometry: top 400x240 (5:3) over bottom 320x240 (4:3) = 400x480 (5:6).
N3DS_STACKED_WIDTH = 400
N3DS_STACKED_HEIGHT = 480
MACOS_TITLEBAR_HEIGHT = 28

_ACTIVE_GUARDS: list[subprocess.Popen] = []
_GUARDS_BY_PID: dict[int, subprocess.Popen] = {}
_CONFIG_OVERRIDE_DEPTH = 0
_CLONEFILE_FN = None
_CLONEFILE_CHECKED = False

_SWIFT_LAUNCH_GUARD = r'''
import AppKit
import CoreGraphics
import Darwin
import Foundation

let args = CommandLine.arguments
guard args.count >= 4 else {
    fputs("usage: guard <mode> <app> <binary> [extra-args...]\n", stderr)
    exit(2)
}
let mode = args[1]
let appPath = args[2]
let appArgs = Array(args.dropFirst(3))

let prevFront = NSWorkspace.shared.frontmostApplication
let cfg = NSWorkspace.OpenConfiguration()
cfg.activates = (mode == "visible")
cfg.hides = (mode == "hidden")
cfg.createsNewApplicationInstance = true
cfg.hidesOthers = false
cfg.arguments = appArgs

var env: [String: String] = [:]
if mode != "visible" {
    env["QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM"] = "1"
}
if let raw = ProcessInfo.processInfo.environment["POKEBW_AZAHAR_ENV_JSON"],
   let data = raw.data(using: .utf8),
   let parsed = try? JSONSerialization.jsonObject(with: data) as? [String: String] {
    for (k, v) in parsed {
        env[k] = v
    }
}
if !env.isEmpty {
    cfg.environment = env
}

var targetPid: pid_t = -1
let nc = NSWorkspace.shared.notificationCenter
var observers: [NSObjectProtocol] = []

if mode == "hidden" {
    let hideIfMatch: (Notification) -> Void = { note in
        if let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication,
           targetPid > 0, app.processIdentifier == targetPid {
            _ = app.hide()
        }
    }
    observers = [
        nc.addObserver(forName: NSWorkspace.willLaunchApplicationNotification, object: nil, queue: nil, using: hideIfMatch),
        nc.addObserver(forName: NSWorkspace.didLaunchApplicationNotification, object: nil, queue: nil, using: hideIfMatch),
        nc.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: nil, using: hideIfMatch),
        nc.addObserver(forName: NSWorkspace.didUnhideApplicationNotification, object: nil, queue: nil, using: hideIfMatch),
    ]
} else if mode == "background" {
    let keepBackground: (Notification) -> Void = { note in
        if let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication,
           targetPid > 0, app.processIdentifier == targetPid {
            prevFront?.activate(options: [])
        }
    }
    observers = [
        nc.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: nil, using: keepBackground),
    ]
}

let sem = DispatchSemaphore(value: 0)
var launched: NSRunningApplication?
var launchError: Error?
NSWorkspace.shared.openApplication(at: URL(fileURLWithPath: appPath), configuration: cfg) { app, err in
    launched = app
    launchError = err
    if let app = app {
        targetPid = app.processIdentifier
        if mode == "hidden" {
            _ = app.hide()
        } else if mode == "background" {
            prevFront?.activate(options: [])
        }
    }
    sem.signal()
}
sem.wait()

guard let app = launched else {
    fputs("Failed to launch Azahar: \(String(describing: launchError))\n", stderr)
    exit(1)
}
let pid = app.processIdentifier
print("PID=\(pid)")
fflush(stdout)

if mode == "visible" {
    for obs in observers { nc.removeObserver(obs) }
    exit(0)
}

var stopRequested = false
signal(SIGTERM, SIG_IGN)
signal(SIGINT, SIG_IGN)
let termSource = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
termSource.setEventHandler { stopRequested = true }
termSource.resume()
let intSource = DispatchSource.makeSignalSource(signal: SIGINT, queue: .main)
intSource.setEventHandler { stopRequested = true }
intSource.resume()

let start = Date()
while !stopRequested && !app.isTerminated && kill(pid, 0) == 0 {
    let elapsed = Date().timeIntervalSince(start)
    RunLoop.current.run(until: Date(timeIntervalSinceNow: elapsed < 3.0 ? 0.01 : 0.1))
    if mode == "hidden" {
        let onScreen = (CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] ?? [])
            .filter {
                ($0[kCGWindowOwnerPID as String] as? Int) == Int(pid) &&
                ($0[kCGWindowLayer as String] as? Int) == 0
            }
        if !onScreen.isEmpty || app.isActive {
            _ = app.hide()
        }
    } else if mode == "background" && app.isActive {
        prevFront?.activate(options: [])
    }
}

for obs in observers { nc.removeObserver(obs) }
'''


def _matches_installed_title_parts(parts: tuple[str, ...]) -> bool:
    return (
        len(parts) == 7
        and all(re.fullmatch(r'[0-9a-f]{32}', p) for p in parts[:2])
        and parts[2:4] == ('title', '00040000')
        and re.fullmatch(r'0b2d[0-9a-f]{2}00', parts[4]) is not None
        and parts[5] == 'content'
        and re.fullmatch(r'[0-9a-f]{8}\.app', parts[6]) is not None
    )


def test_binary(path, *, sdmc_root: Path | None = None):
    """Recognize this project's resident builds, oracle and installed CIAs."""
    resolved = path.resolve()
    title_roots = [AZAHAR_SDMC / 'Nintendo 3DS']
    if sdmc_root is not None:
        title_roots.append(Path(sdmc_root).resolve() / 'Nintendo 3DS')
    for titles in title_roots:
        try:
            installed = resolved.relative_to(titles).parts
        except ValueError:
            installed = ()
        if _matches_installed_title_parts(installed):
            return True
    try:
        parts = resolved.relative_to(BUILD.resolve()).parts
    except ValueError:
        return False
    if parts == ('resident-test', 'resident-test.3dsx'):
        return True
    if len(parts) == 3 and parts[0] == 'replays' and parts[1] == 'apps' and parts[2].endswith(('.cxi', '.app')):
        return True
    if len(parts) == 4 and parts[0] == 'project' and parts[2] in {'resident', 'resident-debug'}:
        game = parts[1].split('-', 1)[0]
        if game in {'black2', 'white2'} and parts[3] == f'{game}-resident.3dsx':
            return True
    # Sandboxed installed CIA under build/replays/.sandboxes/<id>/.../sdmc/Nintendo 3DS/...
    if len(parts) >= 11 and parts[0] == 'replays' and parts[1] == '.sandboxes':
        for idx in range(2, len(parts) - 8):
            if parts[idx:idx + 2] == ('sdmc', 'Nintendo 3DS') and _matches_installed_title_parts(parts[idx + 2:]):
                return True
    return False


def test_processes():
    entries = subprocess.check_output(['ps', '-axww', '-o', 'pid=', '-o', 'command='], text=True)
    prefix = str(EXECUTABLE) + ' '
    found = {}
    for line in entries.splitlines():
        fields = line.split(maxsplit=1)
        if len(fields) != 2 or not fields[1].startswith(prefix):
            continue
        pid, command = fields
        arguments = command[len(prefix):]
        debug = re.match(r'(?:-g|--gdbport) [0-9]+ (.+)$', arguments)
        binary = Path(debug[1] if debug else arguments)
        if test_binary(binary):
            found[int(pid)] = binary
    return found


def resolve_window_mode(window_mode=None, hidden=None):
    """Normalize legacy hidden=bool and explicit window_mode=('hidden'|'background'|'visible')."""
    if window_mode is not None:
        if window_mode not in WINDOW_MODES:
            raise ValueError(f'invalid window_mode {window_mode!r}; expected one of {", ".join(WINDOW_MODES)}')
        return window_mode
    if hidden is True:
        return 'hidden'
    if hidden is False:
        return 'visible'
    return DEFAULT_WINDOW_MODE


def encode_qbytearray(raw: bytes) -> str:
    """Encode bytes into Qt QSettings @ByteArray(...) syntax without hex-escape ambiguity."""
    parts = [r'\0' if b == 0 else f'\\x{b:02x}' for b in raw]
    return '@ByteArray(' + ''.join(parts) + ')'


def build_qt_geometry(
    x: int,
    y: int,
    content_w: int,
    content_h: int,
    *,
    titlebar_h: int = MACOS_TITLEBAR_HEIGHT,
    screen_w: int = 1920,
) -> bytes:
    """Build a QWidget::saveGeometry() v3.0 payload for the given content size."""
    fx1, fy1 = int(x), int(y)
    fx2 = fx1 + int(content_w) - 1
    fy2 = fy1 + int(titlebar_h) + int(content_h) - 1
    nx1, ny1 = fx1, fy1 + int(titlebar_h)
    nx2, ny2 = fx2, fy2
    return struct.pack(
        '>IHHiiiiiiiiibbiiiii',
        0x01D9D0CB, 3, 0,
        fx1, fy1, fx2, fy2,
        nx1, ny1, nx2, ny2,
        0, 0, 0,
        int(screen_w),
        nx1, ny1, nx2, ny2,
    )


def swift_interpreter_cmd(
    *,
    platform: str | None = None,
    is_executable=None,
) -> list[str]:
    """Return a Swift interpreter command that can JIT-link macOS system frameworks.

    Open-source Swift toolchains installed via swiftly fail in `swift -e` JIT mode
    when resolving AppKit Objective-C symbols, so bypass PATH and TOOLCHAINS on
    macOS via Apple's system launcher.
    """
    plat = sys.platform if platform is None else platform
    check = (lambda p: os.path.isfile(p) and os.access(p, os.X_OK)) if is_executable is None else is_executable
    if plat == 'darwin':
        if check('/usr/bin/xcrun'):
            return ['/usr/bin/xcrun', '--toolchain', 'default', 'swift']
        if check('/usr/bin/swift'):
            return ['/usr/bin/swift']
    return ['swift']


def _main_display_size() -> tuple[int, int]:
    """Query the main macOS display logical size in points, with safe fallback."""
    if sys.platform != 'darwin':
        return (1920, 1080)
    try:
        out = subprocess.check_output(
            [*swift_interpreter_cmd(), '-e', 'import CoreGraphics; let b = CGDisplayBounds(CGMainDisplayID()); print(Int(b.width), Int(b.height))'],
            text=True,
            timeout=10,
            stderr=subprocess.DEVNULL,
        ).strip().split()
        if len(out) == 2 and out[0].isdigit() and out[1].isdigit():
            return (int(out[0]), int(out[1]))
    except (OSError, subprocess.SubprocessError):
        pass
    return (1920, 1080)


def compute_3ds_window_dimensions(
    screen_size: tuple[int, int] | None = None,
    scale: float | None = None,
) -> tuple[int, int, bool]:
    """Compute a 3DS-matched 5:6 stacked dual-screen content size (width, height, is_integer_scale)."""
    sw, sh = screen_size or _main_display_size()
    if scale is None:
        # Prefer crisp 2x integer scaling (800x960) when the display fits it cleanly; else 1x (400x480).
        chosen: float = 2.0 if (sh >= 2 * N3DS_STACKED_HEIGHT + 100 and sw >= 2 * N3DS_STACKED_WIDTH + 40) else 1.0
    else:
        chosen = float(scale)
        if chosen <= 0:
            raise ValueError(f'window scale must be positive, got {scale!r}')
    width = max(N3DS_STACKED_WIDTH // 2, int(round(N3DS_STACKED_WIDTH * chosen)))
    height = max(N3DS_STACKED_HEIGHT // 2, int(round(N3DS_STACKED_HEIGHT * chosen)))
    is_int = abs(chosen - round(chosen)) < 1e-6 and round(chosen) >= 1
    return width, height, is_int


def patch_qt_config_text(text: str, section_updates: dict[str, dict[str, str]]) -> str:
    """Update or insert INI keys under specific [Section] headers while preserving other lines."""
    lines = text.splitlines(keepends=True)
    default_eol = '\r\n' if any(line.endswith('\r\n') for line in lines) else '\n'
    out: list[str] = []
    current_section: str | None = None
    seen: dict[str, set[str]] = {sec: set() for sec in section_updates}

    def flush_missing(section: str | None) -> None:
        if section is None or section not in section_updates:
            return
        missing = [
            f'{k}={v}{default_eol}'
            for k, v in section_updates[section].items()
            if k not in seen[section]
        ]
        if not missing:
            return
        # Insert missing keys before trailing blank lines of the section.
        insert_at = len(out)
        while insert_at > 0 and out[insert_at - 1].strip() == '':
            insert_at -= 1
        out[insert_at:insert_at] = missing
        seen[section].update(section_updates[section].keys())

    for line in lines:
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            flush_missing(current_section)
            current_section = stripped[1:-1]
            out.append(line)
            continue
        if current_section in section_updates:
            m = re.match(r'^([^=\r\n]+)=', line)
            if m and m.group(1) in section_updates[current_section]:
                key = m.group(1)
                eol = '\r\n' if line.endswith('\r\n') else '\n'
                out.append(f'{key}={section_updates[current_section][key]}{eol}')
                seen[current_section].add(key)
                continue
        out.append(line)

    flush_missing(current_section)

    for sec, updates in section_updates.items():
        missing = [f'{k}={v}{default_eol}' for k, v in updates.items() if k not in seen[sec]]
        if missing:
            if out and not out[-1].endswith(('\n', '\r')):
                out.append(default_eol)
            if out and out[-1].strip() != '':
                out.append(default_eol)
            out.append(f'[{sec}]{default_eol}')
            out.extend(missing)

    return ''.join(out)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=f'.{path.name}.', dir=path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        tmp_path.replace(path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def build_azahar_config_updates(
    *,
    disable_confirm_close: bool = True,
    aspect_3ds: bool = True,
    window_scale: float | None = None,
    sdmc_dir: Path | None = None,
    nand_dir: Path | None = None,
    screenshots_dir: Path | None = None,
) -> dict[str, dict[str, str]]:
    """Build qt-config.ini section updates for isolated prompt-free 3DS runs."""
    updates: dict[str, dict[str, str]] = {}

    if disable_confirm_close:
        updates.setdefault('UI', {}).update({
            'confirmClose': 'false',
            r'confirmClose\default': 'false',
        })

    if aspect_3ds:
        sw, sh = _main_display_size()
        content_w, content_h, is_int = compute_3ds_window_dimensions((sw, sh), scale=window_scale)
        geom = build_qt_geometry(100, 60, content_w, content_h, screen_w=sw)
        updates.setdefault('Layout', {}).update({
            'layout_option': '0',
            r'layout_option\default': 'false',
        })
        updates.setdefault('UI', {}).update({
            'fullscreen': 'false',
            r'fullscreen\default': 'false',
            'singleWindowMode': 'true',
            r'singleWindowMode\default': 'false',
            'showStatusBar': 'false',
            r'showStatusBar\default': 'false',
            r'UILayout\geometry': encode_qbytearray(geom),
        })
        if not is_int:
            updates.setdefault('Renderer', {}).update({
                'use_integer_scaling': 'false',
                r'use_integer_scaling\default': 'false',
            })

    if sdmc_dir is not None or nand_dir is not None:
        storage = updates.setdefault('Data%20Storage', {})
        storage['use_custom_storage'] = 'false'
        storage[r'use_custom_storage\default'] = 'true'
        if sdmc_dir is not None:
            storage['sdmc_directory'] = str(sdmc_dir.resolve()) + '/'
            storage[r'sdmc_directory\default'] = 'false'
        if nand_dir is not None:
            storage['nand_directory'] = str(nand_dir.resolve()) + '/'
            storage[r'nand_directory\default'] = 'false'

    if screenshots_dir is not None:
        updates.setdefault('UI', {}).update({
            r'Paths\screenshotPath': str(screenshots_dir.resolve()) + '/',
            r'Paths\screenshotPath\default': 'false',
        })

    return updates


@contextmanager
def azahar_config_override(
    config_path: Path = AZAHAR_CONFIG,
    *,
    disable_confirm_close: bool = True,
    aspect_3ds: bool = True,
    window_scale: float | None = None,
):
    """Temporarily configure Azahar for prompt-free exit and 3DS 5:6 aspect ratio, then restore."""
    global _CONFIG_OVERRIDE_DEPTH
    if _CONFIG_OVERRIDE_DEPTH > 0 or not config_path.exists():
        yield
        return
    if config_path.is_symlink() or not config_path.is_file():
        raise ValueError(f'Azahar config must be a regular file (refusing symlink): {config_path}')

    original_bytes = config_path.read_bytes()
    text = original_bytes.decode('utf-8', errors='surrogateescape')
    updates = build_azahar_config_updates(
        disable_confirm_close=disable_confirm_close,
        aspect_3ds=aspect_3ds,
        window_scale=window_scale,
    )

    _CONFIG_OVERRIDE_DEPTH += 1
    try:
        if updates:
            patched = patch_qt_config_text(text, updates)
            _atomic_write_bytes(config_path, patched.encode('utf-8', errors='surrogateescape'))
        yield
    finally:
        _CONFIG_OVERRIDE_DEPTH -= 1
        _atomic_write_bytes(config_path, original_bytes)


def _get_clonefile_fn():
    global _CLONEFILE_FN, _CLONEFILE_CHECKED
    if not _CLONEFILE_CHECKED:
        _CLONEFILE_CHECKED = True
        if sys.platform == 'darwin':
            try:
                lib = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
                fn = lib.clonefile
                fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
                fn.restype = ctypes.c_int
                _CLONEFILE_FN = fn
            except (OSError, AttributeError):
                _CLONEFILE_FN = None
    return _CLONEFILE_FN


def try_apfs_clone(src: Path, dst: Path) -> bool:
    """Attempt a zero-copy APFS clonefile(2) of a file or directory on macOS."""
    fn = _get_clonefile_fn()
    if fn is None or dst.exists() or dst.is_symlink():
        return False
    target = src.resolve() if src.is_symlink() else src
    rc = fn(os.fsencode(target), os.fsencode(dst), 0)
    return rc == 0


def clone_or_copy(src: Path, dst: Path, *, allow_symlink: bool = False) -> str:
    """Populate dst from src using APFS COW clone when possible, falling back to symlink or copy."""
    if try_apfs_clone(src, dst):
        return 'clone'
    target = src.resolve() if src.is_symlink() else src
    if allow_symlink:
        dst.symlink_to(target)
        return 'symlink'
    if target.is_dir():
        shutil.copytree(target, dst, symlinks=True)
    else:
        shutil.copy2(target, dst)
    return 'copy'


def _parse_host_storage_dirs(host_user_dir: Path) -> tuple[Path, Path]:
    """Resolve host SDMC and NAND source directories, respecting custom storage if enabled."""
    sdmc = host_user_dir / 'sdmc'
    nand = host_user_dir / 'nand'
    cfg = host_user_dir / 'config' / 'qt-config.ini'
    if not cfg.is_file() or cfg.is_symlink():
        return sdmc, nand
    in_storage = False
    values: dict[str, str] = {}
    for line in cfg.read_text(errors='replace').splitlines():
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            in_storage = stripped[1:-1] == 'Data%20Storage'
            continue
        if in_storage and '=' in line:
            k, v = line.split('=', 1)
            values[k.strip()] = v.strip()
    if values.get('use_custom_storage', '').lower() == 'true':
        custom_sdmc = values.get('sdmc_directory')
        custom_nand = values.get('nand_directory')
        if custom_sdmc and Path(custom_sdmc).is_dir():
            sdmc = Path(custom_sdmc)
        if custom_nand and Path(custom_nand).is_dir():
            nand = Path(custom_nand)
    return sdmc, nand


def sandbox_env_for_root(root: Path) -> dict[str, str]:
    """Return the XDG environment variables that redirect Azahar into a sandbox root."""
    resolved = Path(root).resolve()
    return {
        'XDG_DATA_HOME': str(resolved / 'xdg-data'),
        'XDG_CONFIG_HOME': str(resolved / 'xdg-config'),
        'XDG_CACHE_HOME': str(resolved / 'xdg-cache'),
    }


@dataclass(frozen=True)
class AzaharSandbox:
    """Self-contained per-run Azahar user/config/cache directory tree."""

    root: Path
    xdg_data_home: Path
    xdg_config_home: Path
    xdg_cache_home: Path
    user_dir: Path
    config_dir: Path
    cache_dir: Path
    config_path: Path
    sdmc_dir: Path
    nand_dir: Path
    log_path: Path
    env: dict[str, str]

    def profile_dir(self, profile_rel: str | Path) -> Path:
        return self.sdmc_dir / Path(profile_rel)

    def replay_dir(self, profile_rel: str | Path) -> Path:
        return self.profile_dir(profile_rel) / 'replay'


_PROFILE_SKIP_NAMES = frozenset({
    'replay',
    'telemetry.otel.jsonl',
    'telemetry_prev.otel.jsonl',
    'log.txt',
    'log-prev.txt',
    'log_prev.txt',
    'log_prev_goal.txt',
    'capture.raw',
    'capture.raw.trace.tsv',
})
_PROFILE_READONLY_EXTENSIONS = frozenset({'.pak', '.json', '.bin'})
_PROFILE_READONLY_DIRS = frozenset({'fmv', 'wide'})


def _reap_stale_sandboxes(base_dir: Path, *, min_age_sec: float = 60.0) -> None:
    """Remove leftover sandbox directories whose owner process no longer exists."""
    if not base_dir.is_dir():
        return
    now = time.time()
    for entry in base_dir.iterdir():
        if not entry.is_dir() or not entry.name.startswith('azahar-sandbox-'):
            continue
        marker = entry / 'owner.pid'
        try:
            stat = marker.stat()
            if now - stat.st_mtime < min_age_sec:
                continue
            owner_pid = int(marker.read_text().strip())
        except (OSError, ValueError):
            continue
        if not pid_alive(owner_pid):
            shutil.rmtree(entry, ignore_errors=True)


def prepare_azahar_sandbox(
    *,
    root: Path | None = None,
    base_dir: Path | None = None,
    host_user_dir: Path = AZAHAR_USER_DIR,
    profile_rel: str | Path | None = None,
    include_installed_titles: bool = False,
    include_live_profile_files: bool = False,
    include_dspfirm: bool = True,
    disable_confirm_close: bool = True,
    aspect_3ds: bool = True,
    window_scale: float | None = None,
    config_overrides: dict[str, dict[str, str]] | None = None,
) -> AzaharSandbox:
    """Create an isolated Azahar XDG sandbox cloned/linked from host assets without mutating host state."""
    if root is None:
        parent = (base_dir or SANDBOX_ROOT).resolve()
        parent.mkdir(parents=True, exist_ok=True)
        _reap_stale_sandboxes(parent)
        sandbox_root = Path(tempfile.mkdtemp(prefix=f'azahar-sandbox-{os.getpid()}-', dir=parent))
    else:
        sandbox_root = Path(root).resolve()
        sandbox_root.mkdir(parents=True, exist_ok=True)

    (sandbox_root / 'owner.pid').write_text(f'{os.getpid()}\n')

    xdg_data = sandbox_root / 'xdg-data'
    xdg_config = sandbox_root / 'xdg-config'
    xdg_cache = sandbox_root / 'xdg-cache'
    user_dir = xdg_data / 'azahar-emu'
    config_dir = xdg_config / 'azahar-emu'
    cache_dir = xdg_cache / 'azahar-emu'
    sdmc_dir = user_dir / 'sdmc'
    nand_dir = user_dir / 'nand'
    screenshots_dir = user_dir / 'screenshots'
    log_dir = user_dir / 'log'

    for d in (user_dir, config_dir, cache_dir, sdmc_dir / '3ds', screenshots_dir, log_dir, user_dir / 'cheats'):
        d.mkdir(parents=True, exist_ok=True)

    host_sdmc, host_nand = _parse_host_storage_dirs(host_user_dir)

    # Config: copy/patch qt-config.ini into sandbox without ever modifying host qt-config.ini.
    host_cfg = host_user_dir / 'config' / 'qt-config.ini'
    base_cfg_text = ''
    if host_cfg.exists():
        if host_cfg.is_symlink() or not host_cfg.is_file():
            raise ValueError(f'Azahar config must be a regular file (refusing symlink): {host_cfg}')
        base_cfg_text = host_cfg.read_bytes().decode('utf-8', errors='surrogateescape')
    updates = build_azahar_config_updates(
        disable_confirm_close=disable_confirm_close,
        aspect_3ds=aspect_3ds,
        window_scale=window_scale,
        sdmc_dir=sdmc_dir,
        nand_dir=nand_dir,
        screenshots_dir=screenshots_dir,
    )
    # The resident alternates GPU display transfers with DMA copies of the
    # native LCD buffer. Emulator upscaling can make only the former sharp.
    # Keep the game's own supersampling and scale the finished LCD image.
    if profile_rel is not None and Path(profile_rel).parts[:2] == ('3ds', 'pokebw-3ds'):
        updates.setdefault('Renderer', {}).update({
            'resolution_factor': '1',
            r'resolution_factor\default': 'false',
        })
        updates.setdefault('Layout', {}).update({
            'filter_mode': 'false',
            r'filter_mode\default': 'false',
        })
    if config_overrides:
        for section, pairs in config_overrides.items():
            updates.setdefault(section, {}).update(pairs)
    patched_cfg = patch_qt_config_text(base_cfg_text, updates)
    config_path = config_dir / 'qt-config.ini'
    _atomic_write_bytes(config_path, patched_cfg.encode('utf-8', errors='surrogateescape'))

    host_custom = host_user_dir / 'config' / 'custom'
    if host_custom.is_dir():
        clone_or_copy(host_custom, config_dir / 'custom', allow_symlink=False)

    # Writable per-instance emulator state (tiny, instant COW clone on APFS).
    if host_nand.is_dir():
        clone_or_copy(host_nand, nand_dir, allow_symlink=False)
    else:
        nand_dir.mkdir(parents=True, exist_ok=True)

    host_sysdata = host_user_dir / 'sysdata'
    if host_sysdata.is_dir():
        clone_or_copy(host_sysdata, user_dir / 'sysdata', allow_symlink=False)
    else:
        (user_dir / 'sysdata').mkdir(parents=True, exist_ok=True)

    # Optional pre-warmed shader cache: only clone via zero-copy APFS COW so non-APFS stays fast.
    host_shaders = host_user_dir / 'shaders'
    if host_shaders.is_dir():
        if not try_apfs_clone(host_shaders, user_dir / 'shaders'):
            (user_dir / 'shaders').mkdir(parents=True, exist_ok=True)
    else:
        (user_dir / 'shaders').mkdir(parents=True, exist_ok=True)

    # Read-only custom textures.
    host_load = host_user_dir / 'load'
    if host_load.is_dir():
        (user_dir / 'load').symlink_to(host_load.resolve())

    # DSP firmware for audio on SDMC (omitted when simulating fresh emulator installs like Manic EMU).
    if include_dspfirm:
        host_dsp = host_sdmc / '3ds' / 'dspfirm.cdc'
        if host_dsp.is_file():
            clone_or_copy(host_dsp, sdmc_dir / '3ds' / 'dspfirm.cdc', allow_symlink=True)

    if include_installed_titles:
        host_titles = host_sdmc / 'Nintendo 3DS'
        if host_titles.is_dir():
            clone_or_copy(host_titles, sdmc_dir / 'Nintendo 3DS', allow_symlink=True)

    # Populate isolated game profile directory (read-only data cloned/linked; replay/ fresh and empty).
    if profile_rel is not None:
        rel = Path(profile_rel)
        dst_profile = sdmc_dir / rel
        (dst_profile / 'replay').mkdir(parents=True, exist_ok=True)
        host_profile = host_sdmc / rel
        if host_profile.is_dir():
            for item in host_profile.iterdir():
                name = item.name
                if name in _PROFILE_SKIP_NAMES or name.startswith('shot_') or '.bak' in name:
                    continue
                if not include_live_profile_files and name.endswith('.sav'):
                    continue
                allow_sym = (
                    (item.is_dir() and name in _PROFILE_READONLY_DIRS)
                    or (item.is_file() and item.suffix in _PROFILE_READONLY_EXTENSIONS and name != 'nvram.bin')
                )
                clone_or_copy(item, dst_profile / name, allow_symlink=allow_sym)

    return AzaharSandbox(
        root=sandbox_root,
        xdg_data_home=xdg_data,
        xdg_config_home=xdg_config,
        xdg_cache_home=xdg_cache,
        user_dir=user_dir,
        config_dir=config_dir,
        cache_dir=cache_dir,
        config_path=config_path,
        sdmc_dir=sdmc_dir,
        nand_dir=nand_dir,
        log_path=log_dir / 'azahar_log.txt',
        env=sandbox_env_for_root(sandbox_root),
    )


@contextmanager
def azahar_sandbox(
    *,
    root: Path | None = None,
    base_dir: Path | None = None,
    host_user_dir: Path = AZAHAR_USER_DIR,
    profile_rel: str | Path | None = None,
    include_installed_titles: bool = False,
    include_live_profile_files: bool = False,
    include_dspfirm: bool = True,
    disable_confirm_close: bool = True,
    aspect_3ds: bool = True,
    window_scale: float | None = None,
    config_overrides: dict[str, dict[str, str]] | None = None,
    keep: bool | None = None,
):
    """Context manager that creates a per-run isolated Azahar sandbox and removes it on exit."""
    keep_dir = bool(keep) if keep is not None else os.environ.get('POKEBW_KEEP_SANDBOX') == '1'
    sb = prepare_azahar_sandbox(
        root=root,
        base_dir=base_dir,
        host_user_dir=host_user_dir,
        profile_rel=profile_rel,
        include_installed_titles=include_installed_titles,
        include_live_profile_files=include_live_profile_files,
        include_dspfirm=include_dspfirm,
        disable_confirm_close=disable_confirm_close,
        aspect_3ds=aspect_3ds,
        window_scale=window_scale,
        config_overrides=config_overrides,
    )
    try:
        yield sb
    finally:
        if not keep_dir:
            shutil.rmtree(sb.root, ignore_errors=True)


def _terminate_guard_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=1.5)
    except (OSError, subprocess.TimeoutExpired):
        try:
            proc.kill()
            proc.wait(timeout=1.0)
        except (OSError, subprocess.TimeoutExpired):
            pass


def stop_guard(pid: int | None = None) -> None:
    """Terminate the window-guard helper for a specific Azahar PID (or all guards when pid is None)."""
    if pid is not None:
        proc = _GUARDS_BY_PID.pop(pid, None)
        if proc is not None:
            if proc in _ACTIVE_GUARDS:
                _ACTIVE_GUARDS.remove(proc)
            _terminate_guard_proc(proc)
        return
    for tracked_pid in list(_GUARDS_BY_PID):
        proc = _GUARDS_BY_PID.pop(tracked_pid, None)
        if proc is not None:
            if proc in _ACTIVE_GUARDS:
                _ACTIVE_GUARDS.remove(proc)
            _terminate_guard_proc(proc)
    while _ACTIVE_GUARDS:
        _terminate_guard_proc(_ACTIVE_GUARDS.pop())


def stop_guards() -> None:
    """Terminate any active background window-guard helper processes."""
    stop_guard(None)


def pid_alive(pid: int) -> bool:
    """Return True if pid exists and is not a zombie."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        state = subprocess.check_output(
            ['ps', '-p', str(pid), '-o', 'state='],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return bool(state) and not state.startswith('Z')
    except (OSError, subprocess.SubprocessError):
        return False


def close_instance(pid: int | None) -> None:
    """Close only the specific Azahar instance identified by pid without disturbing sibling runs."""
    if pid is None:
        return
    stop_guard(pid)
    if not pid_alive(pid):
        return
    # Azahar links SDL2 which intercepts SIGTERM without Qt draining it, and
    # GUI quit events (kAEQuitApplication) trigger the "Would you like to exit now?"
    # confirmation dialog. SIGKILL closes the target instance immediately with no prompt.
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return
        time.sleep(0.05)
    raise RuntimeError(f'Azahar test instance (pid {pid}) did not close')


def close_tests():
    """Close project Azahar test instances immediately without triggering exit prompts."""
    stop_guards()
    processes = test_processes()
    if not processes:
        return
    # Azahar links SDL2 which intercepts SIGTERM without Qt draining it, and
    # GUI quit events (kAEQuitApplication) trigger the "Would you like to exit now?"
    # confirmation dialog. SIGKILL closes test instances immediately with no prompt.
    for pid in processes:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if not test_processes():
            return
        time.sleep(0.05)
    raise RuntimeError('an Azahar test instance did not close')


def log_version(log):
    try:
        info = log.stat()
        return info.st_ino, info.st_mtime_ns, info.st_size
    except FileNotFoundError:
        return None


def launch_azahar(
    binary,
    *,
    gdb_port=None,
    window_mode=DEFAULT_WINDOW_MODE,
    env: dict[str, str] | None = None,
) -> int:
    """Launch Azahar in hidden (zero-window), background-window, or visible mode and return its PID."""
    mode = resolve_window_mode(window_mode=window_mode)
    debug = ['-g', str(gdb_port)] if gdb_port else []
    app_args = [*debug, str(binary)]

    guard_env = os.environ.copy()
    if env:
        guard_env['POKEBW_AZAHAR_ENV_JSON'] = json.dumps({str(k): str(v) for k, v in env.items()})
    else:
        guard_env.pop('POKEBW_AZAHAR_ENV_JSON', None)

    proc = subprocess.Popen(
        [*swift_interpreter_cmd(), '-e', _SWIFT_LAUNCH_GUARD, mode, str(APP), *app_args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=guard_env,
    )
    assert proc.stdout is not None
    first_line = proc.stdout.readline().strip()
    proc.stdout.close()
    if not first_line.startswith('PID='):
        err = proc.stderr.read().strip() if proc.stderr else ''
        _terminate_guard_proc(proc)
        raise RuntimeError(f'failed to launch Azahar in {mode} mode: {err or first_line or "no PID reported"}')
    pid = int(first_line.split('=', 1)[1])
    if mode == 'visible':
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            _terminate_guard_proc(proc)
    else:
        _ACTIVE_GUARDS.append(proc)
        _GUARDS_BY_PID[pid] = proc
    return pid


@contextmanager
def launched_azahar(
    binary,
    *,
    gdb_port=None,
    window_mode=DEFAULT_WINDOW_MODE,
    env: dict[str, str] | None = None,
):
    """Launch a single Azahar instance and guarantee only that PID is torn down on exit."""
    pid = launch_azahar(binary, gdb_port=gdb_port, window_mode=window_mode, env=env)
    try:
        yield pid
    finally:
        close_instance(pid)


def _scan_log_for_marker(log: Path, marker: bytes) -> str | None:
    try:
        size = log.stat().st_size
        with log.open('rb') as stream:
            stream.seek(max(0, size - 256 * 1024))
            chunk = stream.read()
        for line in chunk.splitlines():
            if marker in line:
                return line.decode(errors='replace').rstrip()
        if b'"resourceLogs"' in chunk:
            import otel_tool
            marker_str = marker.decode('utf-8', errors='ignore')
            for rec_line in otel_tool.extract_searchable_log_text(chunk.decode('utf-8', errors='ignore')).splitlines():
                if marker_str in rec_line:
                    return rec_line
    except FileNotFoundError:
        return None
    return None


def wait_for_log_marker(
    pid: int | None,
    log: Path,
    marker: bytes,
    timeout: float,
    *,
    previous=None,
    binary: Path | None = None,
) -> str:
    """Wait until log receives marker while monitoring only the launched Azahar PID."""
    started = time.monotonic()
    seen = pid is not None and pid_alive(pid)
    while time.monotonic() - started < timeout:
        current = log_version(log)
        if current is not None and current != previous:
            found = _scan_log_for_marker(log, marker)
            if found is not None:
                return found
        if pid is not None:
            running = pid_alive(pid)
        else:
            running = binary in test_processes().values()
        if not running:
            # Final check in case the marker was flushed right before exit.
            current = log_version(log)
            if current is not None and current != previous:
                found = _scan_log_for_marker(log, marker)
                if found is not None:
                    return found
            if seen or time.monotonic() - started > 15:
                raise RuntimeError('Azahar closed before writing the requested log marker')
        seen |= running
        time.sleep(0.25)
    raise RuntimeError(f'Azahar test timed out after {timeout} seconds')


def wait_for_result(
    binary,
    log,
    marker,
    timeout,
    gdb_port=None,
    hidden=None,
    *,
    window_mode=None,
    window_scale=None,
    configure_azahar=True,
    env: dict[str, str] | None = None,
    pid_out: list[int] | None = None,
):
    mode = resolve_window_mode(window_mode=window_mode, hidden=hidden)
    previous = log_version(log)
    ctx = azahar_config_override(window_scale=window_scale) if configure_azahar else _noop_context()
    with ctx:
        pid = launch_azahar(binary, gdb_port=gdb_port, window_mode=mode, env=env)
        if pid_out is not None:
            pid_out.append(pid)
        return wait_for_log_marker(pid, log, marker, timeout, previous=previous, binary=binary)


@contextmanager
def _noop_context():
    yield


def normalize_capture(source, destination):
    """Keep a portable sRGB preview alongside the untouched macOS capture.

    Convert the display profile, retain alpha, and write a fresh image without
    platform metadata for consistent downstream viewers. Keep the native PNG
    as evidence; preview appearance alone never establishes a pixel failure.
    """
    from io import BytesIO
    from PIL import Image, ImageCms

    with Image.open(source) as captured:
        rgba = captured.convert('RGBA')
        rgb = rgba.convert('RGB')
        srgb = ImageCms.createProfile('sRGB')
        profile = captured.info.get('icc_profile')
        if profile:
            rgb = ImageCms.profileToProfile(
                rgb, ImageCms.ImageCmsProfile(BytesIO(profile)), srgb,
                outputMode='RGB')
        portable = Image.new('RGBA', rgba.size)
        portable.paste(rgb)
        portable.putalpha(rgba.getchannel('A'))
        portable.save(destination, icc_profile=ImageCms.ImageCmsProfile(srgb).tobytes())


def capture_window(binary, destination, *, pid: int | None = None):
    if pid is None:
        pids = [p for p, path in test_processes().items() if path == binary]
        if len(pids) != 1:
            raise RuntimeError('could not identify the Azahar test window owner')
        target_pid = pids[0]
    else:
        target_pid = int(pid)
    window = subprocess.check_output([*swift_interpreter_cmd(), '-e', '''
import CoreGraphics
import Foundation
let pid = Int(CommandLine.arguments[1])!
func bestWindow(_ option: CGWindowListOption) -> Int? {
    let windows = CGWindowListCopyWindowInfo(option, kCGNullWindowID)
        as? [[String: Any]] ?? []
    let matches = windows.filter {
        ($0[kCGWindowOwnerPID as String] as? Int) == pid &&
        ($0[kCGWindowLayer as String] as? Int) == 0
    }
    func area(_ window: [String: Any]) -> Double {
        guard let b = window[kCGWindowBounds as String] as? [String: Double] else { return 0 }
        return (b["Width"] ?? 0) * (b["Height"] ?? 0)
    }
    return matches.max(by: { area($0) < area($1) })?[kCGWindowNumber as String] as? Int
}
if let id = bestWindow(.optionOnScreenOnly) ?? bestWindow(.optionAll) {
    print(id)
}
''', str(target_pid)], text=True, timeout=25).strip()
    if not window.isdecimal():
        raise RuntimeError('Azahar has no window to capture')
    destination = Path(destination)
    native = destination.with_name(destination.stem + '.native.png')
    subprocess.run(['screencapture', '-x', '-l', window, str(native)],
                   check=True, timeout=10)
    normalize_capture(native, destination)


def interrupted(signum, _frame):
    raise SystemExit(128 + signum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path, nargs='?')
    parser.add_argument('--log', type=Path)
    parser.add_argument('--until', help='literal text that the new run must write')
    parser.add_argument('--timeout', type=int, default=480)
    parser.add_argument('--screenshot', type=Path, help='capture the test window before closing it')
    parser.add_argument('--gdb-port', type=int, help='enable the Azahar debugger for this test run')
    parser.add_argument(
        '--xdg-root',
        type=Path,
        help='use a pre-prepared isolated Azahar sandbox root (parallel-safe, no global lock or host config writes)',
    )
    parser.add_argument(
        '--sandbox-profile',
        help='create a temporary isolated Azahar sandbox for this SDMC profile relative path (e.g. 3ds/pokebw-3ds/black2-dev)',
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--window-mode',
        choices=WINDOW_MODES,
        help='how to display Azahar: hidden (no window, default), background (unfocused window), or visible',
    )
    mode_group.add_argument('--hidden', action='store_true', help='run Azahar completely hidden with no visible window (default)')
    mode_group.add_argument('--background', action='store_true', help='run Azahar in a background window without stealing focus')
    mode_group.add_argument('--visible', action='store_true', help='show Azahar in a normal foreground window')
    parser.add_argument(
        '--window-scale',
        type=float,
        help='scale factor for the 3DS 400x480 dual-screen window (default: auto 2x or 1x to fit display)',
    )
    parser.add_argument('--cleanup', action='store_true', help='close existing project test instances only')
    args = parser.parse_args()
    if args.cleanup:
        if (args.binary or args.log or args.until is not None or args.screenshot
                or args.gdb_port or args.xdg_root or args.sandbox_profile):
            parser.error('--cleanup does not take replay arguments')
    else:
        if not args.binary or not args.log or not args.until or args.timeout < 1:
            parser.error('a binary, --log, --until, and a positive timeout are required')
        if args.xdg_root and args.sandbox_profile:
            parser.error('--xdg-root and --sandbox-profile are mutually exclusive')
        if args.gdb_port is not None and not 1 <= args.gdb_port <= 65535:
            parser.error('--gdb-port must be between 1 and 65535')
        if args.window_scale is not None and args.window_scale <= 0:
            parser.error('--window-scale must be positive')
        args.binary = args.binary.resolve()
        sdmc_root = (args.xdg_root.resolve() / 'xdg-data/azahar-emu/sdmc') if args.xdg_root else None
        if not test_binary(args.binary, sdmc_root=sdmc_root) or not args.binary.is_file():
            parser.error('binary must be a built resident debug application or the resident oracle')

    if args.window_mode:
        window_mode = args.window_mode
    elif args.visible:
        window_mode = 'visible'
    elif args.background:
        window_mode = 'background'
    else:
        window_mode = DEFAULT_WINDOW_MODE

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    BUILD.mkdir(exist_ok=True)

    if args.cleanup:
        try:
            close_tests()
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            parser.exit(1, f'{error}\n')
        return

    # Isolated sandbox modes: fully parallel across worktrees and threads, zero global lock.
    if args.xdg_root or args.sandbox_profile:
        try:
            if args.sandbox_profile:
                sb_ctx = azahar_sandbox(profile_rel=args.sandbox_profile, window_scale=args.window_scale)
            else:
                sb_ctx = _noop_context()
            with sb_ctx as sb:
                env = sb.env if sb is not None else sandbox_env_for_root(args.xdg_root)
                target_log = args.log
                if sb is not None and not target_log.is_absolute():
                    target_log = sb.profile_dir(args.sandbox_profile) / target_log
                previous = log_version(target_log)
                with launched_azahar(args.binary, gdb_port=args.gdb_port, window_mode=window_mode, env=env) as pid:
                    result = wait_for_log_marker(pid, target_log, args.until.encode(), args.timeout, previous=previous)
                    if args.screenshot:
                        capture_window(args.binary, args.screenshot, pid=pid)
                print(result)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            parser.exit(1, f'{error}\n')
        return

    # Legacy shared-profile mode: serialize across worktrees with a global lock and only close our own PID.
    with GLOBAL_LEGACY_LOCK.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(1, 'an Azahar shared-profile test runner is already active (use --xdg-root or replay_harness.py for parallel isolated runs)\n')
        try:
            with azahar_config_override(window_scale=args.window_scale):
                previous = log_version(args.log)
                with launched_azahar(args.binary, gdb_port=args.gdb_port, window_mode=window_mode) as pid:
                    result = wait_for_log_marker(pid, args.log, args.until.encode(), args.timeout, previous=previous)
                    if args.screenshot:
                        capture_window(args.binary, args.screenshot, pid=pid)
            print(result)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
