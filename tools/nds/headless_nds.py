#!/usr/bin/env python3
"""
100% Headless, Multi-Worktree-Isolated NDS Emulator Runner (libretro melonDS DS).

Guarantees:
  - Zero GUI windows, zero focus stealing, zero macOS CGEvent/keyboard/mouse injection.
  - Full cross-worktree & concurrent-process isolation:
      * Every HeadlessNDS instance gets its own private temp dir under
        `<worktree>/build/headless_tmp/run_<pid>_<rand>/` for libretro `sys/` & `save/`.
      * Source `.sav` fixtures are read-only (copied into the private `save/` dir).
      * Never reads or writes `~/Library/Preferences/melonDS`, `~/Library/Application Support/melonDS`,
        or shared `/tmp` state.
      * Libretro core lives in `<worktree>/build/libretro/melondsds_libretro.dylib`
        and can be atomically bootstrapped (`--ensure-core`) without races.

Usage:
  python3 tools/nds/headless_nds.py \
    --rom roms/boundless_black2_vol1.nds \
    --sav /path/to/save.sav \
    --out-dir build/headless_out/my_run \
    wait 240 tap A 1 wait 180 shot screen.png
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import mmap
import io
import os
import platform
import struct
import sys
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORE_DIR = REPO_ROOT / 'build' / 'libretro'
DEFAULT_CORE_PATH = DEFAULT_CORE_DIR / 'melondsds_libretro.dylib'
DEFAULT_TMP_ROOT = REPO_ROOT / 'build' / 'headless_tmp'

LIBRETRO_MAC_ARM64_URL = (
    'https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/melondsds_libretro.dylib.zip'
)
LIBRETRO_MAC_X64_URL = (
    'https://buildbot.libretro.com/nightly/apple/osx/x86_64/latest/melondsds_libretro.dylib.zip'
)

# libretro constants
RETRO_ENVIRONMENT_SET_ROTATION = 1
RETRO_ENVIRONMENT_GET_OVERSCAN = 2
RETRO_ENVIRONMENT_GET_CAN_DUPE = 3
RETRO_ENVIRONMENT_SET_MESSAGE = 6
RETRO_ENVIRONMENT_SHUTDOWN = 7
RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL = 8
RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY = 9
RETRO_ENVIRONMENT_SET_PIXEL_FORMAT = 10
RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS = 11
RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK = 12
RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE = 13
RETRO_ENVIRONMENT_SET_HW_RENDER = 14
RETRO_ENVIRONMENT_GET_VARIABLE = 15
RETRO_ENVIRONMENT_SET_VARIABLES = 16
RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE = 17
RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME = 18
RETRO_ENVIRONMENT_GET_LIBRETRO_PATH = 19
RETRO_ENVIRONMENT_GET_RUMBLE_INTERFACE = 23
RETRO_ENVIRONMENT_GET_INPUT_DEVICE_CAPABILITIES = 24
RETRO_ENVIRONMENT_GET_LOG_INTERFACE = 27
RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY = 31
RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO = 32
RETRO_ENVIRONMENT_SET_CONTROLLER_INFO = 35
RETRO_ENVIRONMENT_SET_MEMORY_MAPS = 36
RETRO_ENVIRONMENT_SET_GEOMETRY = 37
RETRO_ENVIRONMENT_GET_USERNAME = 38
RETRO_ENVIRONMENT_GET_LANGUAGE = 39
RETRO_ENVIRONMENT_GET_CURRENT_SOFTWARE_FRAMEBUFFER = 40
RETRO_ENVIRONMENT_GET_VFS_INTERFACE = 45
RETRO_ENVIRONMENT_GET_LED_INTERFACE = 46
RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE = 47
RETRO_ENVIRONMENT_GET_INPUT_BITMASKS = 51
RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION = 52
RETRO_ENVIRONMENT_SET_CORE_OPTIONS = 53
RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL = 54
RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY = 55
RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER = 56
RETRO_ENVIRONMENT_GET_DISK_CONTROL_INTERFACE_VERSION = 57
RETRO_ENVIRONMENT_GET_MESSAGE_INTERFACE_VERSION = 59
RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2 = 67
RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL = 68
RETRO_ENVIRONMENT_GET_JIT_CAPABLE = 74
RETRO_ENVIRONMENT_GET_MICROPHONE_INTERFACE = 75

RETRO_PIXEL_FORMAT_0RGB1555 = 0
RETRO_PIXEL_FORMAT_XRGB8888 = 1
RETRO_PIXEL_FORMAT_RGB565 = 2

RETRO_DEVICE_JOYPAD = 1
RETRO_DEVICE_MOUSE = 2
RETRO_DEVICE_POINTER = 6

RETRO_DEVICE_ID_JOYPAD_B = 0
RETRO_DEVICE_ID_JOYPAD_Y = 1
RETRO_DEVICE_ID_JOYPAD_SELECT = 2
RETRO_DEVICE_ID_JOYPAD_START = 3
RETRO_DEVICE_ID_JOYPAD_UP = 4
RETRO_DEVICE_ID_JOYPAD_DOWN = 5
RETRO_DEVICE_ID_JOYPAD_LEFT = 6
RETRO_DEVICE_ID_JOYPAD_RIGHT = 7
RETRO_DEVICE_ID_JOYPAD_A = 8
RETRO_DEVICE_ID_JOYPAD_X = 9
RETRO_DEVICE_ID_JOYPAD_L = 10
RETRO_DEVICE_ID_JOYPAD_R = 11
RETRO_DEVICE_ID_JOYPAD_MASK = 256

RETRO_DEVICE_ID_POINTER_X = 0
RETRO_DEVICE_ID_POINTER_Y = 1
RETRO_DEVICE_ID_POINTER_PRESSED = 2

RETRO_MEMORY_SAVE_RAM = 0
RETRO_MEMORY_SYSTEM_RAM = 2

BUTTON_MAP = {
    'B': RETRO_DEVICE_ID_JOYPAD_B,
    'Y': RETRO_DEVICE_ID_JOYPAD_Y,
    'SELECT': RETRO_DEVICE_ID_JOYPAD_SELECT,
    'START': RETRO_DEVICE_ID_JOYPAD_START,
    'UP': RETRO_DEVICE_ID_JOYPAD_UP,
    'DOWN': RETRO_DEVICE_ID_JOYPAD_DOWN,
    'LEFT': RETRO_DEVICE_ID_JOYPAD_LEFT,
    'RIGHT': RETRO_DEVICE_ID_JOYPAD_RIGHT,
    'A': RETRO_DEVICE_ID_JOYPAD_A,
    'X': RETRO_DEVICE_ID_JOYPAD_X,
    'L': RETRO_DEVICE_ID_JOYPAD_L,
    'R': RETRO_DEVICE_ID_JOYPAD_R,
}


class RetroVariable(ctypes.Structure):
    _fields_ = [
        ('key', ctypes.c_char_p),
        ('value', ctypes.c_char_p),
    ]


class RetroGameInfo(ctypes.Structure):
    _fields_ = [
        ('path', ctypes.c_char_p),
        ('data', ctypes.c_void_p),
        ('size', ctypes.c_size_t),
        ('meta', ctypes.c_char_p),
    ]


class RetroSystemInfo(ctypes.Structure):
    _fields_ = [
        ('library_name', ctypes.c_char_p),
        ('library_version', ctypes.c_char_p),
        ('valid_extensions', ctypes.c_char_p),
        ('need_fullpath', ctypes.c_bool),
        ('block_extract', ctypes.c_bool),
    ]


class RetroGameGeometry(ctypes.Structure):
    _fields_ = [
        ('base_width', ctypes.c_uint),
        ('base_height', ctypes.c_uint),
        ('max_width', ctypes.c_uint),
        ('max_height', ctypes.c_uint),
        ('aspect_ratio', ctypes.c_float),
    ]


class RetroSystemTiming(ctypes.Structure):
    _fields_ = [
        ('fps', ctypes.c_double),
        ('sample_rate', ctypes.c_double),
    ]


class RetroSystemAvInfo(ctypes.Structure):
    _fields_ = [
        ('geometry', RetroGameGeometry),
        ('timing', RetroSystemTiming),
    ]


ENV_CB = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_uint, ctypes.c_void_p)
VIDEO_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_size_t)
AUDIO_SAMPLE_CB = ctypes.CFUNCTYPE(None, ctypes.c_int16, ctypes.c_int16)
AUDIO_BATCH_CB = ctypes.CFUNCTYPE(ctypes.c_size_t, ctypes.POINTER(ctypes.c_int16), ctypes.c_size_t)
INPUT_POLL_CB = ctypes.CFUNCTYPE(None)
INPUT_STATE_CB = ctypes.CFUNCTYPE(ctypes.c_int16, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint)
# Safe sink for libretro's printf-style logger (reads only fixed args level, fmt; ignores varargs).
LOG_CB = ctypes.CFUNCTYPE(None, ctypes.c_int, ctypes.c_char_p)


class RetroLogCallback(ctypes.Structure):
    _fields_ = [('log', LOG_CB)]


def ensure_core(core_path: Path | None = None) -> Path:
    """Ensure worktree-local libretro melonDS DS core exists, downloading atomically if absent."""
    target = Path(core_path) if core_path else Path(os.environ.get('HEADLESS_NDS_CORE', DEFAULT_CORE_PATH))
    if target.is_file() and target.stat().st_size > 100_000:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    arch = platform.machine().lower()
    url = LIBRETRO_MAC_ARM64_URL if arch in ('arm64', 'aarch64') else LIBRETRO_MAC_X64_URL
    req = urllib.request.Request(url, headers={'User-Agent': 'headless-nds/1.0'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        zbytes = resp.read()
    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        dylib_name = next(n for n in zf.namelist() if n.endswith('.dylib'))
        raw = zf.read(dylib_name)
    # Atomic temp-file write + replace so concurrent worktrees/processes never see a partial dylib
    tmp = target.parent / f'.{target.name}.{os.getpid()}.tmp'
    try:
        tmp.write_bytes(raw)
        os.chmod(tmp, 0o755)
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    return target


def write_png_rgb(path: str | Path, width: int, height: int, rgb_bytes: bytes) -> None:
    """Minimal zero-dependency PNG writer for 24-bit RGB buffers."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', crc)

    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgb_bytes[y * stride : (y + 1) * stride])

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    png = (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', ihdr)
        + chunk(b'IDAT', zlib.compress(bytes(raw), 6))
        + chunk(b'IEND', b'')
    )
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png)


class HeadlessNDS:
    def __init__(
        self,
        core_path: str | Path | None = None,
        rom_path: str | Path = '',
        sav_path: str | Path | None = None,
        verbose: bool = False,
        tmp_root: str | Path | None = None,
        console_mode: str = 'ds',
        clock: str | None = None,
        quiet_core: bool = True,
    ):
        self.core_path = str(ensure_core(Path(core_path) if core_path else None).resolve())
        self.rom_path = str(Path(rom_path).resolve())
        self.sav_path = str(Path(sav_path).resolve()) if sav_path else None
        self.verbose = verbose
        self.quiet_core = quiet_core and not verbose

        # Worktree-local, PID-isolated temp root (never touches shared /tmp or user Library dirs)
        root = Path(tmp_root) if tmp_root else DEFAULT_TMP_ROOT
        root.mkdir(parents=True, exist_ok=True)
        self._tmpdir = tempfile.TemporaryDirectory(prefix=f'run_{os.getpid()}_', dir=str(root))
        self.sys_dir = Path(self._tmpdir.name) / 'sys'
        self.save_dir = Path(self._tmpdir.name) / 'save'
        self.sys_dir.mkdir()
        self.save_dir.mkdir()
        self._sys_dir_b = str(self.sys_dir).encode()
        self._save_dir_b = str(self.save_dir).encode()

        self.pixel_format = RETRO_PIXEL_FORMAT_0RGB1555
        self.fb_width = 0
        self.fb_height = 0
        self.fb_pitch = 0
        self.fb_raw = b''
        self._capture_fb = True
        self.frame_count = 0

        # Active inputs (strictly virtual, in-process)
        self.buttons_mask = 0
        self.touch_pressed = False
        self.touch_x = 0  # DS pixel 0..255
        self.touch_y = 0  # DS pixel 0..191

        # Isolated core options (software render, audio/mic off, single-threaded renderer, deterministic layout)
        self._vars: dict[bytes, bytes] = {
            b'melonds_boot_mode': b'direct',
            b'melonds_console_mode': console_mode.encode(),
            b'melonds_jit_enable': b'disabled',
            b'melonds_screen_layout': b'top-bottom',
            b'melonds_screen_gap': b'0',
            b'melonds_touch_mode': b'touch',
            b'melonds_opengl_renderer': b'disabled',
            b'melonds_render_mode': b'software',
            b'melonds_threaded_renderer': b'disabled',
            b'melonds_audio_bitdepth': b'10bit',
            b'melonds_audio_interpolation': b'disabled',
            b'melonds_mic_input': b'silence',
            b'melonds_mic_input_active': b'hold',
            b'melonds_firmware_wfc_dns': b'0.0.0.0',
            b'melonds_network_mode': b'indirect',
            b'melonds_number_of_screen_layouts': b'1',
            b'melonds_screen_layout1': b'top-bottom',
            b'melonds_show_unsupported_features': b'disabled',
            b'melonds_show_mic_state': b'disabled',
            b'melonds_show_cursor': b'never',
        }

        if clock is not None:
            self._vars[b'melonds_start_time_mode'] = b'absolute'
            parts = (*clock.split('-'), '0')
            for field, value in zip(('year', 'month', 'day', 'hour', 'minute', 'second'), parts, strict=True):
                self._vars[f'melonds_start_time_absolute_{field}'.encode()] = str(int(value)).encode()

        self.lib = ctypes.CDLL(self.core_path)
        self._setup_sigs()
        self._bind_callbacks()

        self.lib.retro_init()
        self._load_game()

    def _setup_sigs(self) -> None:
        lib = self.lib
        lib.retro_set_environment.argtypes = [ENV_CB]
        lib.retro_set_video_refresh.argtypes = [VIDEO_CB]
        lib.retro_set_audio_sample.argtypes = [AUDIO_SAMPLE_CB]
        lib.retro_set_audio_sample_batch.argtypes = [AUDIO_BATCH_CB]
        lib.retro_set_input_poll.argtypes = [INPUT_POLL_CB]
        lib.retro_set_input_state.argtypes = [INPUT_STATE_CB]
        lib.retro_init.argtypes = []
        lib.retro_deinit.argtypes = []
        lib.retro_get_system_info.argtypes = [ctypes.POINTER(RetroSystemInfo)]
        lib.retro_get_system_av_info.argtypes = [ctypes.POINTER(RetroSystemAvInfo)]
        lib.retro_load_game.argtypes = [ctypes.POINTER(RetroGameInfo)]
        lib.retro_load_game.restype = ctypes.c_bool
        lib.retro_unload_game.argtypes = []
        lib.retro_run.argtypes = []
        lib.retro_get_memory_data.argtypes = [ctypes.c_uint]
        lib.retro_get_memory_data.restype = ctypes.c_void_p
        lib.retro_get_memory_size.argtypes = [ctypes.c_uint]
        lib.retro_get_memory_size.restype = ctypes.c_size_t
        lib.retro_serialize_size.argtypes = []
        lib.retro_serialize_size.restype = ctypes.c_size_t
        lib.retro_serialize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        lib.retro_serialize.restype = ctypes.c_bool
        lib.retro_unserialize.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        lib.retro_unserialize.restype = ctypes.c_bool

    def _bind_callbacks(self) -> None:
        def log_cb(level: int, fmt: bytes) -> None:
            if not self.quiet_core and fmt:
                sys.stderr.write(f'[core:{level}] {fmt.decode("utf-8", "replace")}')

        self._log_cb = LOG_CB(log_cb)

        def env_cb(cmd: int, data: int) -> bool:
            base_cmd = cmd & ~0x10000
            if base_cmd == RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
                cb = ctypes.cast(data, ctypes.POINTER(RetroLogCallback)).contents
                cb.log = self._log_cb
                return True
            if base_cmd == RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
                fmt = ctypes.cast(data, ctypes.POINTER(ctypes.c_int)).contents.value
                self.pixel_format = fmt
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_char_p)).contents.value = self._sys_dir_b
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_char_p)).contents.value = self._save_dir_b
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_VARIABLE:
                var = ctypes.cast(data, ctypes.POINTER(RetroVariable)).contents
                val = self._vars.get(var.key)
                if val is not None:
                    var.value = val
                    return True
                var.value = None
                return False
            if base_cmd == RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_bool)).contents.value = False
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_CAN_DUPE:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_bool)).contents.value = True
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_INPUT_BITMASKS:
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_INPUT_DEVICE_CAPABILITIES:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_uint64)).contents.value = (
                    (1 << RETRO_DEVICE_JOYPAD) | (1 << RETRO_DEVICE_POINTER) | (1 << RETRO_DEVICE_MOUSE)
                )
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_uint)).contents.value = 0
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_JIT_CAPABLE:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_bool)).contents.value = False
                return True
            if base_cmd in (
                RETRO_ENVIRONMENT_SET_VARIABLES,
                RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS,
                RETRO_ENVIRONMENT_SET_CONTROLLER_INFO,
                RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME,
                RETRO_ENVIRONMENT_SET_GEOMETRY,
                RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO,
                RETRO_ENVIRONMENT_SET_MEMORY_MAPS,
                RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY,
                RETRO_ENVIRONMENT_SET_MESSAGE,
                RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL,
            ):
                return True
            if base_cmd == RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
                ctypes.cast(data, ctypes.POINTER(ctypes.c_int)).contents.value = 1  # video only
                return True
            return False

        def video_cb(data: int, width: int, height: int, pitch: int) -> None:
            if not data:
                return
            self.fb_width = width
            self.fb_height = height
            self.fb_pitch = pitch
            if self._capture_fb:
                self.fb_raw = ctypes.string_at(data, height * pitch)

        def input_poll_cb() -> None:
            pass

        def input_state_cb(port: int, device: int, index: int, id_: int) -> int:
            if port != 0:
                return 0
            if device == RETRO_DEVICE_JOYPAD:
                if id_ == RETRO_DEVICE_ID_JOYPAD_MASK:
                    return self.buttons_mask & 0xFFFF
                return 1 if ((self.buttons_mask >> id_) & 1) else 0
            if device == RETRO_DEVICE_POINTER:
                if id_ == RETRO_DEVICE_ID_POINTER_PRESSED:
                    return 1 if self.touch_pressed else 0
                if not self.touch_pressed:
                    return 0
                if id_ == RETRO_DEVICE_ID_POINTER_X:
                    nx = ((self.touch_x + 0.5) / 256.0) * 2.0 - 1.0
                    return max(-0x7FFF, min(0x7FFF, int(round(nx * 0x7FFF))))
                if id_ == RETRO_DEVICE_ID_POINTER_Y:
                    full_y = 192.0 + self.touch_y + 0.5
                    ny = (full_y / 384.0) * 2.0 - 1.0
                    return max(-0x7FFF, min(0x7FFF, int(round(ny * 0x7FFF))))
            return 0

        self._env_cb = ENV_CB(env_cb)
        self._video_cb = VIDEO_CB(video_cb)
        # Register NULL audio callbacks so melonDS DS skips C->Python callback crossings every frame.
        self._audio_sample_cb = AUDIO_SAMPLE_CB(0)
        self._audio_batch_cb = AUDIO_BATCH_CB(0)
        self._input_poll_cb = INPUT_POLL_CB(input_poll_cb)
        self._input_state_cb = INPUT_STATE_CB(input_state_cb)

        self.lib.retro_set_environment(self._env_cb)
        self.lib.retro_set_video_refresh(self._video_cb)
        self.lib.retro_set_audio_sample(self._audio_sample_cb)
        self.lib.retro_set_audio_sample_batch(self._audio_batch_cb)
        self.lib.retro_set_input_poll(self._input_poll_cb)
        self.lib.retro_set_input_state(self._input_state_cb)

    def _load_game(self) -> None:
        sysinfo = RetroSystemInfo()
        self.lib.retro_get_system_info(ctypes.byref(sysinfo))
        if self.verbose:
            print(f'Core: {sysinfo.library_name.decode()} {sysinfo.library_version.decode()} (need_fullpath={sysinfo.need_fullpath})')

        rom_bytes_buf = None
        rom_path_b = self.rom_path.encode()
        if self.sav_path and not os.path.isfile(self.sav_path):
            raise FileNotFoundError(f'Explicit --sav file does not exist: {self.sav_path}')
        if self.sav_path:
            sav_bytes = Path(self.sav_path).read_bytes()
            for ext in ('.srm', '.sav'):
                (self.save_dir / (Path(self.rom_path).stem + ext)).write_bytes(sav_bytes)

        with open(self.rom_path, 'rb') as rom_file:
            self.rom_sha256 = hashlib.file_digest(rom_file, 'sha256').hexdigest()

        info = RetroGameInfo()
        info.path = rom_path_b
        if not sysinfo.need_fullpath:
            # Copy-on-write map: parallel workers share one page-cached ROM instead of 512 MB each.
            with open(self.rom_path, 'rb') as rom_file:
                rom_map = mmap.mmap(rom_file.fileno(), 0, access=mmap.ACCESS_COPY)
            rom_bytes_buf = (ctypes.c_char * len(rom_map)).from_buffer(rom_map)
            info.data = ctypes.addressof(rom_bytes_buf)
            info.size = len(rom_map)
        else:
            info.data = None
            info.size = 0

        ok = self.lib.retro_load_game(ctypes.byref(info))
        if not ok:
            raise RuntimeError(f'retro_load_game failed for {self.rom_path}')

        self._rom_buf = rom_bytes_buf

        if self.sav_path and os.path.isfile(self.sav_path):
            sav_data = Path(self.sav_path).read_bytes()
            mem_ptr = self.lib.retro_get_memory_data(RETRO_MEMORY_SAVE_RAM)
            mem_sz = self.lib.retro_get_memory_size(RETRO_MEMORY_SAVE_RAM)
            if self.verbose:
                print(f'SRAM: ptr={mem_ptr:#x} size={mem_sz} (sav file={len(sav_data)})')
            if mem_ptr and mem_sz > 0:
                ctypes.memmove(mem_ptr, sav_data, min(len(sav_data), mem_sz))

    def __enter__(self) -> 'HeadlessNDS':
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def run_frames(self, count: int) -> None:
        if count <= 0:
            return
        if count > 1:
            self._capture_fb = False
            try:
                for _ in range(count - 1):
                    self.lib.retro_run()
                    self.frame_count += 1
            finally:
                self._capture_fb = True
        self.lib.retro_run()
        self.frame_count += 1

    def set_buttons(self, buttons: list[str] | tuple[str, ...]) -> None:
        mask = 0
        for b in buttons:
            key = str(b).upper()
            if key in BUTTON_MAP:
                mask |= 1 << BUTTON_MAP[key]
        self.buttons_mask = mask

    def set_touch(self, x: int, y: int) -> None:
        self.touch_x = int(x)
        self.touch_y = int(y)
        self.touch_pressed = True

    def clear_touch(self) -> None:
        self.touch_pressed = False

    def tap(self, btn: str, hold: int = 6, gap: int = 12) -> None:
        bit = 1 << BUTTON_MAP[btn.upper()]
        self.buttons_mask |= bit
        self.run_frames(hold)
        self.buttons_mask &= ~bit
        self.run_frames(gap)

    def touch(self, x: int, y: int, hold: int = 8, gap: int = 16) -> None:
        self.touch_x = x
        self.touch_y = y
        self.touch_pressed = True
        self.run_frames(hold)
        self.touch_pressed = False
        self.run_frames(gap)

    def nonblack_pct(self, region: str = 'both') -> float:
        raw = self.fb_raw
        if not raw:
            return 0.0
        half = len(raw) // 2
        buf = raw[:half] if region == 'top' else (raw[half:] if region == 'bot' else raw)
        step = 16
        total = max(1, len(buf) // step)
        nz = sum(1 for i in range(0, len(buf) - 2, step) if buf[i] or buf[i + 1] or buf[i + 2])
        return 100.0 * nz / total

    def read_main_ram(self, addr: int, size: int) -> bytes:
        """Read bytes from DS Main RAM (0x02000000..0x023FFFFF)."""
        if not (0x02000000 <= addr and addr + size <= 0x02400000):
            raise ValueError(f'Address range {addr:#x}+{size:#x} outside 4 MB Main RAM')
        mem_ptr = self.lib.retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM)
        mem_sz = self.lib.retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM)
        off = addr - 0x02000000
        if mem_ptr and mem_sz >= off + size:
            return ctypes.string_at(mem_ptr + off, size)
        # Fallback: extract directly from in-memory savestate (offset 0x24 = Main RAM base)
        sz = self.lib.retro_serialize_size()
        buf = ctypes.create_string_buffer(sz)
        if not self.lib.retro_serialize(buf, sz):
            raise RuntimeError('retro_serialize failed')
        return buf.raw[0x24 + off : 0x24 + off + size]

    def write_main_ram(self, addr: int, data: bytes) -> None:
        """Write bytes directly into DS Main RAM (0x02000000..0x023FFFFF)."""
        size = len(data)
        if not (0x02000000 <= addr and addr + size <= 0x02400000):
            raise ValueError(f'Address range {addr:#x}+{size:#x} outside 4 MB Main RAM')
        mem_ptr = self.lib.retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM)
        mem_sz = self.lib.retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM)
        off = addr - 0x02000000
        if mem_ptr and mem_sz >= off + size:
            ctypes.memmove(mem_ptr + off, data, size)
            return
        # Fallback: patch in-memory savestate and unserialize
        sz = self.lib.retro_serialize_size()
        buf = ctypes.create_string_buffer(sz)
        if not self.lib.retro_serialize(buf, sz):
            raise RuntimeError('retro_serialize failed')
        raw = bytearray(buf.raw)
        raw[0x24 + off : 0x24 + off + size] = data
        patched = ctypes.create_string_buffer(bytes(raw), sz)
        if not self.lib.retro_unserialize(patched, sz):
            raise RuntimeError('retro_unserialize failed after RAM write')

    def get_rgb_frame(self) -> tuple[int, int, bytes]:
        w, h, pitch, raw = self.fb_width, self.fb_height, self.fb_pitch, self.fb_raw
        if not raw or w == 0 or h == 0:
            raise RuntimeError('No framebuffer captured yet')
        if self.pixel_format == RETRO_PIXEL_FORMAT_XRGB8888:
            try:
                from PIL import Image
                return w, h, Image.frombuffer('RGB', (w, h), raw, 'raw', 'BGRX', pitch, 1).tobytes()
            except Exception:
                pass
        rgb = bytearray(w * h * 3)
        if self.pixel_format == RETRO_PIXEL_FORMAT_XRGB8888:
            dst = 0
            for y in range(h):
                row_off = y * pitch
                for x in range(w):
                    p = row_off + x * 4
                    rgb[dst] = raw[p + 2]
                    rgb[dst + 1] = raw[p + 1]
                    rgb[dst + 2] = raw[p]
                    dst += 3
        elif self.pixel_format == RETRO_PIXEL_FORMAT_RGB565:
            dst = 0
            for y in range(h):
                row_off = y * pitch
                for x in range(w):
                    v = raw[row_off + x * 2] | (raw[row_off + x * 2 + 1] << 8)
                    rgb[dst] = ((v >> 11) & 0x1F) * 255 // 31
                    rgb[dst + 1] = ((v >> 5) & 0x3F) * 255 // 63
                    rgb[dst + 2] = (v & 0x1F) * 255 // 31
                    dst += 3
        else:
            dst = 0
            for y in range(h):
                row_off = y * pitch
                for x in range(w):
                    v = raw[row_off + x * 2] | (raw[row_off + x * 2 + 1] << 8)
                    rgb[dst] = ((v >> 10) & 0x1F) * 255 // 31
                    rgb[dst + 1] = ((v >> 5) & 0x1F) * 255 // 31
                    rgb[dst + 2] = (v & 0x1F) * 255 // 31
                    dst += 3
        return w, h, bytes(rgb)

    def save_screenshot(self, out_path: str | Path) -> None:
        w, h, rgb = self.get_rgb_frame()
        write_png_rgb(out_path, w, h, rgb)

    def save_state(self, path: str | Path) -> None:
        sz = self.lib.retro_serialize_size()
        buf = ctypes.create_string_buffer(sz)
        if not self.lib.retro_serialize(buf, sz):
            raise RuntimeError('retro_serialize failed')
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        # Write sidecar + state atomically so concurrent worktrees sharing the global
        # nds-state-cache never observe a partially written savestate.
        tmp_state = out.parent / f'.{out.name}.{os.getpid()}.tmp'
        hash_out = out.with_suffix(out.suffix + '.rom_sha256')
        tmp_hash = hash_out.parent / f'.{hash_out.name}.{os.getpid()}.tmp'
        try:
            tmp_state.write_bytes(buf.raw)
            tmp_hash.write_text(self.rom_sha256 + '\n')
            os.replace(tmp_state, out)
            os.replace(tmp_hash, hash_out)
        finally:
            tmp_state.unlink(missing_ok=True)
            tmp_hash.unlink(missing_ok=True)

    def load_state(self, path: str | Path, *, allow_rom_mismatch: bool = False) -> None:
        src = Path(path)
        hash_file = src.with_suffix(src.suffix + '.rom_sha256')
        if not allow_rom_mismatch:
            if not hash_file.is_file():
                raise RuntimeError(
                    f'Refusing savestate without ROM hash sidecar ({hash_file}); '
                    f'stale states can execute old overlay code from a prior ROM build.'
                )
            recorded = hash_file.read_text().strip()
            if recorded != self.rom_sha256:
                raise RuntimeError(
                    f'Savestate {src} was created for ROM sha256={recorded[:12]}..., '
                    f'but current ROM is {self.rom_sha256[:12]}... — boot fresh from .sav!'
                )
        data = src.read_bytes()
        buf = ctypes.create_string_buffer(data, len(data))
        if not self.lib.retro_unserialize(buf, len(data)):
            raise RuntimeError('retro_unserialize failed')

    def close(self) -> None:
        if getattr(self, '_closed', False):
            return
        self._closed = True
        self.lib.retro_unload_game()
        self.lib.retro_deinit()
        self._tmpdir.cleanup()


def main() -> None:
    ap = argparse.ArgumentParser(description='Headless, worktree-isolated libretro melonDS NDS runner')
    ap.add_argument('--core', default=None, help='Path to melondsds_libretro.dylib (default: build/libretro/...)')
    ap.add_argument('--ensure-core', action='store_true', help='Download core into build/libretro if missing and exit')
    ap.add_argument('--rom', default=None)
    ap.add_argument('--sav', default=None)
    ap.add_argument('--out-dir', default=None, help='Base dir for relative shot/save_state paths (default: worktree-local)')
    ap.add_argument('--console-mode', default='ds', choices=('ds', 'dsi'))
    ap.add_argument('--verbose', action='store_true')
    ap.add_argument('cmds', nargs=argparse.REMAINDER)
    args = ap.parse_args()

    if args.ensure_core and not args.rom:
        p = ensure_core(Path(args.core) if args.core else None)
        print(f'Core ready: {p}')
        return
    if not args.rom:
        ap.error('--rom is required unless --ensure-core is used alone')

    out_dir = Path(args.out_dir) if args.out_dir else (REPO_ROOT / 'build' / 'headless_out' / f'pid_{os.getpid()}')

    def resolve_out(p: str) -> Path:
        pp = Path(p)
        return pp if pp.is_absolute() else (out_dir / pp)

    with HeadlessNDS(args.core, args.rom, args.sav, verbose=args.verbose, console_mode=args.console_mode) as nds:
        cmds = args.cmds
        if cmds and cmds[0] == '--':
            cmds = cmds[1:]
        i = 0
        while i < len(cmds):
            c = cmds[i]
            if c == 'wait':
                nds.run_frames(int(cmds[i + 1]))
                i += 2
            elif c == 'tap':
                btn = cmds[i + 1]
                n = int(cmds[i + 2])
                for _ in range(n):
                    nds.tap(btn)
                i += 3
            elif c == 'touch':
                nds.touch(int(cmds[i + 1]), int(cmds[i + 2]))
                i += 3
            elif c == 'shot':
                dest = resolve_out(cmds[i + 1])
                nds.save_screenshot(dest)
                print(f'Saved {dest} ({nds.fb_width}x{nds.fb_height}, frame={nds.frame_count})')
                i += 2
            elif c == 'save_state':
                dest = resolve_out(cmds[i + 1])
                nds.save_state(dest)
                print(f'Saved state {dest} (frame={nds.frame_count})')
                i += 2
            elif c == 'load_state':
                src = resolve_out(cmds[i + 1])
                nds.load_state(src)
                print(f'Loaded state {src}')
                i += 2
            else:
                raise ValueError(f'Unknown command: {c}')


if __name__ == '__main__':
    main()
