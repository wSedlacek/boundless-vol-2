#!/usr/bin/env python3
"""Save-collection manager and background/hidden replay harness for pokebw-3ds.

Zero real keyboard input, zero focus stealing:
- Drives Azahar exclusively via in-emulator deterministic `replay/input-script.txt`
  (with full ZL fast-forward support) and in-emulator framebuffer captures
  (`replay/shots.txt` -> pixel-exact 400x240 top + 320x240 bottom RGB565 dumps).
- Launches Azahar completely hidden (`window_mode='hidden'`, zero visible window,
  zero focus stealing) or in a background window (`window_mode='background'`),
  with prompt-free exit (`confirmClose=false` + immediate teardown) and exact 3DS
  5:6 dual-screen window aspect ratio, runs inside the isolated `<sd_dir>/replay/`
  subdirectory without ever touching your live save, decodes native PNGs & contact
  sheets, parses FPS/overlay/capture telemetry, and closes Azahar cleanly on exit.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parents[1]
BUILD = ROOT / 'build'
sys.path[:0] = [str(ROOT), str(TOOLS_DIR)]
from tools.workspace import resolve_shared_dir  # noqa: E402
COLLECTION_DIR = resolve_shared_dir('build/save-collection', require_file='catalog.json')
CATALOG_PATH = COLLECTION_DIR / 'catalog.json'
SCENARIOS_PATH = ROOT / 'tests' / 'replays' / 'scenarios.json'
WIDESCREEN_FIXTURES_PATH = ROOT / 'tests' / 'replays' / 'widescreen' / 'fixtures.json'
AZAHAR_SDMC = Path.home() / 'Library/Application Support/Azahar/sdmc'

import otel_tool  # noqa: E402
import run_azahar_test  # noqa: E402
import save_factory  # noqa: E402
import save_image  # noqa: E402
import settings_registry  # noqa: E402

SAVE_SIZE_VANILLA = 512 * 1024
SAVE_SIZE_BOUNDLESS = 1024 * 1024
VALID_SAVE_SIZES = (SAVE_SIZE_VANILLA, SAVE_SIZE_BOUNDLESS)
SHOT_MAGIC = 0x53574250  # "PBWS"

REPLAY_CONTROL_FILES = (
    'save.sav', 'input-script.txt', 'shots.txt', 'capture.txt', 'clock.txt',
    'remaster.txt', 'options.txt', 'settings.bin', 'telemetry.otel.jsonl',
    'telemetry_prev.otel.jsonl', 'capture.raw', 'capture.raw.trace.tsv',
)

VALID_SCRIPT_BUTTONS = frozenset({
    'A', 'B', 'SELECT', 'START', 'RIGHT', 'LEFT', 'UP', 'DOWN', 'R', 'L', 'X', 'Y', 'ZL',
})

TARGETS = {
    'boundless-b2-debug': {
        'kind': 'debug-cxi',
        'compat': 'boundless-b2',
        'cxi': BUILD / 'replays/apps/boundless-b2-debug.cxi',
        'elf': BUILD / 'project/black2-boundless-b2/resident-debug/black2-resident.elf',
        'cia_dir': BUILD / 'cia-variants/boundless-b2',
        'cia_stem': 'boundless-b2',
        'profile_rel': '3ds/pokebw-3ds/boundless-b2',
        'sd_dir': AZAHAR_SDMC / '3ds/pokebw-3ds/boundless-b2',
        'expected_save_size': SAVE_SIZE_BOUNDLESS,
    },
    'black2-debug': {
        'kind': '3dsx',
        'binary': BUILD / 'project/black2/resident-debug/black2-resident.3dsx',
        'profile_rel': '3ds/pokebw-3ds/black2-dev',
        'sd_dir': AZAHAR_SDMC / '3ds/pokebw-3ds/black2-dev',
        'expected_save_size': SAVE_SIZE_VANILLA,
    },
    'white2-debug': {
        'kind': '3dsx',
        'binary': BUILD / 'project/white2/resident-debug/white2-resident.3dsx',
        'profile_rel': '3ds/pokebw-3ds/white2-dev',
        'sd_dir': AZAHAR_SDMC / '3ds/pokebw-3ds/white2-dev',
        'expected_save_size': SAVE_SIZE_VANILLA,
    },
}

_ZONE_ID_TO_NAME_CACHE: dict[int, str] | None = None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_zone_id_map() -> dict[int, str]:
    global _ZONE_ID_TO_NAME_CACHE
    if _ZONE_ID_TO_NAME_CACHE is not None:
        return _ZONE_ID_TO_NAME_CACHE
    try:
        import make_replay_scene

        _, names, _ = make_replay_scene.pinned_metadata()
        _ZONE_ID_TO_NAME_CACHE = {value: name for name, value in names.items()}
    except Exception:
        _ZONE_ID_TO_NAME_CACHE = {}
    return _ZONE_ID_TO_NAME_CACHE


def inspect_save_bytes(data: bytes, zone_map: dict[int, str] | None = None) -> dict:
    """Inspect a 512 KiB retail BW2 or 1 MiB Boundless Black 2 save image."""
    size = len(data)
    if size not in VALID_SAVE_SIZES:
        raise ValueError(
            f'unsupported save size {size} bytes (expected {SAVE_SIZE_VANILLA} or {SAVE_SIZE_BOUNDLESS})'
        )
    is_blank = all(b == 0xFF for b in data[:4096]) or all(b == 0x00 for b in data[:4096])
    loc_offset = save_image.BLOCKS[28][0] + 0x80
    zone_id = struct.unpack_from('<H', data, loc_offset)[0]
    x_raw, y_raw, z_raw = struct.unpack_from('<iii', data, loc_offset + 4)
    zmap = zone_map if zone_map is not None else load_zone_id_map()
    if is_blank:
        zone_name = 'NEW_GAME'
        pos = [0.0, 0.0, 0.0]
    else:
        zone_name = zmap.get(zone_id, f'ZONE_{zone_id}')
        pos = [round(x_raw / 65536.0, 2), round(y_raw / 65536.0, 2), round(z_raw / 65536.0, 2)]

    info: dict = {
        'size_bytes': size,
        'sha256': sha256_bytes(data),
        'variant_guess': 'boundless-b2-debug' if size == SAVE_SIZE_BOUNDLESS else 'black2-debug',
        'blank': is_blank,
        'zone_id': None if is_blank else zone_id,
        'zone_name': zone_name,
        'pos': pos,
    }
    if size == SAVE_SIZE_VANILLA:
        if is_blank:
            info['cartridge_valid'] = False
        else:
            copies = save_image.inspect(data)
            info['cartridge_valid'] = any(c['layout'] == 'cartridge' and not c['bad_blocks'] for c in copies)
            info['copies'] = [
                {'offset': c['offset'], 'layout': c['layout'], 'bad_blocks': len(c['bad_blocks'])}
                for c in copies
            ]
    else:
        ext_slice = data[SAVE_SIZE_VANILLA:SAVE_SIZE_VANILLA + 4096]
        info['has_ext_save'] = any(b not in (0x00, 0xFF) for b in ext_slice)
    return info


# ---------------------------------------------------------------------------
# Save collection catalog
# ---------------------------------------------------------------------------

def load_catalog(catalog_path: Path = CATALOG_PATH) -> dict:
    if not catalog_path.exists():
        return {'schema': 1, 'saves': {}}
    return json.loads(catalog_path.read_text())


def save_catalog(catalog: dict, catalog_path: Path = CATALOG_PATH) -> None:
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix='.catalog.', suffix='.tmp', dir=catalog_path.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(json.dumps(catalog, indent=2, sort_keys=True) + '\n')
        tmp.replace(catalog_path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def validate_slug(slug: str) -> str:
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}', slug):
        raise ValueError(f'invalid save/scenario id {slug!r}: use letters, digits, ".", "_", "-"')
    return slug


def add_save_to_collection(
    source_path: Path,
    save_id: str,
    *,
    variant: str | None = None,
    tags: list[str] | None = None,
    description: str = '',
    source_label: str | None = None,
    force: bool = False,
    collection_dir: Path = COLLECTION_DIR,
) -> dict:
    validate_slug(save_id)
    src = Path(source_path)
    if not src.is_file():
        raise FileNotFoundError(f'save file not found: {src}')
    data = src.read_bytes()
    meta = inspect_save_bytes(data)

    catalog_path = collection_dir / 'catalog.json'
    catalog = load_catalog(catalog_path)
    if save_id in catalog['saves'] and not force:
        raise ValueError(f'save id {save_id!r} already exists (pass --force to overwrite)')

    collection_dir.mkdir(parents=True, exist_ok=True)
    dest = collection_dir / f'{save_id}.sav'
    dest.write_bytes(data)

    entry = {
        'id': save_id,
        'file': dest.name,
        'variant': variant or meta['variant_guess'],
        'size_bytes': meta['size_bytes'],
        'sha256': meta['sha256'],
        'blank': meta['blank'],
        'zone_id': meta['zone_id'],
        'zone_name': meta['zone_name'],
        'pos': meta['pos'],
        'tags': sorted({t.strip() for t in (tags or []) if t.strip()}),
        'description': description,
        'source': source_label or str(src.resolve()),
        'added_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }
    catalog['saves'][save_id] = entry
    save_catalog(catalog, catalog_path)
    return entry


def resolve_save(save_ref: str, collection_dir: Path = COLLECTION_DIR) -> tuple[Path, dict]:
    """Resolve a save by catalog ID or filesystem path."""
    catalog = load_catalog(collection_dir / 'catalog.json')
    if save_ref in catalog['saves']:
        entry = catalog['saves'][save_ref]
        path = collection_dir / entry['file']
        if not path.is_file():
            raise FileNotFoundError(f'catalog save {save_ref!r} points to missing file {path}')
        return path, entry
    p = Path(save_ref)
    if p.is_file():
        meta = inspect_save_bytes(p.read_bytes())
        return p.resolve(), {
            'id': p.stem,
            'file': p.name,
            'variant': meta['variant_guess'],
            **meta,
        }
    raise FileNotFoundError(
        f'save {save_ref!r} not found in {collection_dir / "catalog.json"} or on disk '
        f'(run "python3 tools/port/replay_harness.py saves bootstrap" to import local saves)'
    )


def pull_save_from_nsa(
    save_id: str,
    *,
    host: str = '10.0.0.46:8080',
    save_dir: str = 'boundless-b2',
    remote_name: str = 'save.sav',
    variant: str | None = None,
    tags: list[str] | None = None,
    description: str = '',
    force: bool = False,
    collection_dir: Path = COLLECTION_DIR,
) -> dict:
    remote_path = f'/3ds/pokebw-3ds/{save_dir}/{remote_name}'
    url = f'http://{host}/api/file?path={urllib.parse.quote(remote_path, safe="/")}'
    req = urllib.request.Request(url, headers={'X-Pin': ''})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    with tempfile.NamedTemporaryFile(suffix='.sav', delete=False) as tmp:
        tmp.write(data)
        tmp_path = Path(tmp.name)
    try:
        return add_save_to_collection(
            tmp_path,
            save_id,
            variant=variant,
            tags=tags,
            description=description or f'Pulled from 3DS NSA ({remote_path})',
            source_label=f'nsa://{host}{remote_path}',
            force=force,
            collection_dir=collection_dir,
        )
    finally:
        tmp_path.unlink(missing_ok=True)


def bootstrap_save_collection(collection_dir: Path = COLLECTION_DIR) -> list[dict]:
    """Import well-known existing local saves into build/save-collection/ without overwriting."""
    candidates = [
        (
            'boundless-castelia-double',
            BUILD / 'save-backups/Boundless-Black-2-3ds-20261211-121224.sav',
            'boundless-b2-debug',
            ['battle', 'double-battle', 'dialogue', 'cutin', 'transitions', 'boundless'],
            'Castelia Sewers right before Team Plasma double battle (Moo-moo Lv28 + Hugh)',
        ),
        (
            'boundless-route19-starter',
            BUILD / 'boundless-analysis/save_backup_0712.sav',
            'boundless-b2-debug',
            ['overworld', 'early-game', 'route19', 'menus', 'boundless'],
            'Early-game Boundless Black 2 on Route 19 right after starter',
        ),
        (
            'rocs-black2-castelia',
            BUILD / 'external-save-fixtures/rocs-black2/source.sav',
            'black2-debug',
            ['vanilla', 'overworld', 'castelia', 'progressed'],
            'RoCs-PC progressed Black 2 USA collection save in Castelia City',
        ),
        (
            'rocs-join-florist',
            BUILD / 'external-save-fixtures/rocs-black2/join-florist-scene.sav',
            'black2-debug',
            ['vanilla', 'shop', 'join-avenue', 'widescreen'],
            'Synthetic Join Avenue Florist storefront scene derived from RoCs-PC save',
        ),
    ]
    catalog = load_catalog(collection_dir / 'catalog.json')
    added = []
    for save_id, path, variant, tags, desc in candidates:
        if save_id in catalog['saves'] or not path.is_file():
            continue
        entry = add_save_to_collection(
            path,
            save_id,
            variant=variant,
            tags=tags,
            description=desc,
            collection_dir=collection_dir,
        )
        added.append(entry)

    if 'vanilla-new-game' not in catalog['saves']:
        with tempfile.NamedTemporaryFile(suffix='.sav', delete=False) as tmp:
            tmp.write(b'\xff' * SAVE_SIZE_VANILLA)
            tmp_path = Path(tmp.name)
        try:
            entry = add_save_to_collection(
                tmp_path,
                'vanilla-new-game',
                variant='black2-debug',
                tags=['vanilla', 'new-game', 'startup', 'intro'],
                description='Blank 512 KiB 0xFF new-game save image for startup/intro routes',
                source_label='generated:512KiB-0xFF',
                collection_dir=collection_dir,
            )
            added.append(entry)
        finally:
            tmp_path.unlink(missing_ok=True)
    return added


# ---------------------------------------------------------------------------
# In-emulator script & shot compiler (zero host keyboard input!)
# ---------------------------------------------------------------------------

def _format_keys(keys: list[str] | str | None, zl: bool = False) -> str:
    parts: list[str] = []
    if isinstance(keys, str):
        if keys and keys != '-':
            parts.extend(p.strip().upper() for p in keys.split('+') if p.strip())
    elif keys:
        parts.extend(str(p).strip().upper() for p in keys if str(p).strip())
    if zl and 'ZL' not in parts:
        parts.append('ZL')
    if not parts:
        return '-'
    for p in parts:
        if p in VALID_SCRIPT_BUTTONS:
            continue
        m_touch = re.fullmatch(r'T(\d+)_(\d+)', p)
        if m_touch and int(m_touch.group(1)) < 256 and int(m_touch.group(2)) < 192:
            continue
        raise ValueError(f'unsupported script button {p!r}; valid: {sorted(VALID_SCRIPT_BUTTONS)} or T<x>_<y>')
    return '+'.join(parts)


def compile_script_and_shots(steps: list[dict]) -> tuple[str, str, dict[int, str]]:
    """Compile high-level scenario steps into (input-script.txt, shots.txt, frame->label map)."""
    script_lines: list[str] = []
    shot_lines: list[str] = []
    shot_labels: dict[int, str] = {}
    frame = 0
    shot_on_done = False

    def emit(count: int, key_spec: str) -> None:
        nonlocal frame
        if count <= 0:
            return
        script_lines.append(f'{count} {key_spec}')
        frame += count

    def walk(items: list[dict], inherit_zl: bool = False) -> None:
        nonlocal shot_on_done
        for step in items:
            zl = bool(step.get('zl', inherit_zl))
            if 'wait' in step:
                emit(int(step['wait']), _format_keys(None, zl=zl))
            elif 'keys' in step and 'frames' in step:
                emit(int(step['frames']), _format_keys(step['keys'], zl=zl))
            elif 'hold' in step and 'frames' in step:
                emit(int(step['frames']), _format_keys(step['hold'], zl=zl))
            elif 'tap' in step:
                rep = int(step.get('repeat', 1))
                hold_f = int(step.get('frames', 6))
                gap_f = int(step.get('gap', 14))
                btn_spec = _format_keys(step['tap'], zl=zl)
                gap_spec = _format_keys(None, zl=zl)
                for _ in range(rep):
                    emit(hold_f, btn_spec)
                    if gap_f > 0:
                        emit(gap_f, gap_spec)
            elif 'shot' in step:
                label = validate_slug(str(step['shot']))
                target_frame = max(1, frame)
                shot_lines.append(f'at {target_frame}')
                shot_labels[target_frame] = label
            elif 'shot_done' in step:
                shot_on_done = bool(step['shot_done'])
            elif 'shot_range' in step and 'actions' in step:
                cfg = step['shot_range']
                start_f = max(1, frame)
                walk(step['actions'], inherit_zl=zl)
                end_f = max(start_f, frame)
                step_f = max(1, int(cfg.get('step', 15)))
                prefix = validate_slug(str(cfg.get('prefix', 'seq')))
                shot_lines.append(f'range {start_f} {end_f} {step_f}')
                idx = 0
                for fr in range(start_f, end_f + 1, step_f):
                    shot_labels.setdefault(fr, f'{prefix}_{idx:03d}')
                    idx += 1
            elif 'repeat' in step and 'actions' in step:
                for _ in range(int(step['repeat'])):
                    walk(step['actions'], inherit_zl=zl)
            else:
                raise ValueError(f'unsupported script step: {step!r}')

    walk(steps)
    if shot_on_done or not shot_lines:
        shot_lines.append('done')
    return '\n'.join(script_lines) + '\n', '\n'.join(shot_lines) + '\n', shot_labels


def parse_adhoc_script_keys(spec: str, *, zl: bool = False) -> list[dict]:
    """Parse concise CLI macro like 'wait:480,A*4,UP:40,shot:ow' into script steps."""
    steps: list[dict] = []
    for raw in spec.split(','):
        token = raw.strip()
        if not token:
            continue
        # A trailing '+' holds ZL (fast-forward) for this step alone, e.g. 'A+' or 'wait:30+'
        step_zl = zl
        if token.endswith('+') and len(token) > 1:
            token = token[:-1].strip()
            step_zl = True
        low = token.lower()
        if low.startswith('wait:'):
            steps.append({'wait': int(token.split(':', 1)[1]), 'zl': step_zl})
        elif low.startswith('shot:'):
            steps.append({'shot': token.split(':', 1)[1].strip()})
        elif ':' in token:
            btn, fr = token.split(':', 1)
            steps.append({'hold': btn.strip().upper(), 'frames': int(fr), 'zl': step_zl})
        elif '*' in token:
            btn, rep = token.split('*', 1)
            steps.append({'tap': btn.strip().upper(), 'frames': 6, 'gap': 18, 'repeat': int(rep), 'zl': step_zl})
        else:
            steps.append({'tap': token.upper(), 'frames': 6, 'gap': 20, 'zl': step_zl})
    return steps


# ---------------------------------------------------------------------------
# In-emulator RGB565 framebuffer decoder & contact sheet builder
# ---------------------------------------------------------------------------

def rgb565_to_rgb888(raw_bytes: bytes, width: int, height: int) -> bytes:
    """Convert little-endian RGB565 (R5[15:11] G6[10:5] B5[4:0]) to packed RGB888."""
    count = width * height
    if len(raw_bytes) != count * 2:
        raise ValueError(f'expected {count * 2} RGB565 bytes for {width}x{height}, got {len(raw_bytes)}')
    out = bytearray(count * 3)
    pixels = struct.unpack(f'<{count}H', raw_bytes)
    j = 0
    for px in pixels:
        r = (px >> 11) & 0x1F
        g = (px >> 5) & 0x3F
        b = px & 0x1F
        out[j] = (r << 3) | (r >> 2)
        out[j + 1] = (g << 2) | (g >> 4)
        out[j + 2] = (b << 3) | (b >> 2)
        j += 3
    return bytes(out)


def decode_shot_raw(raw_path: Path, out_dir: Path, label: str | None = None) -> dict:
    """Decode a PBWS raw framebuffer dump into top, bottom, and combined PNGs."""
    from PIL import Image

    blob = raw_path.read_bytes()
    if len(blob) < 16:
        raise ValueError(f'truncated shot file: {raw_path}')
    magic, top_wh, bot_wh, game_frame = struct.unpack_from('<4I', blob, 0)
    if magic != SHOT_MAGIC:
        raise ValueError(f'bad shot magic 0x{magic:08x} in {raw_path}')
    top_w, top_h = top_wh & 0xFFFF, (top_wh >> 16) & 0xFFFF
    bot_w, bot_h = bot_wh & 0xFFFF, (bot_wh >> 16) & 0xFFFF
    top_bytes = top_w * top_h * 2
    bot_bytes = bot_w * bot_h * 2
    if len(blob) != 16 + top_bytes + bot_bytes:
        raise ValueError(f'unexpected shot size {len(blob)} in {raw_path}')

    top_rgb = rgb565_to_rgb888(blob[16:16 + top_bytes], top_w, top_h)
    bot_rgb = rgb565_to_rgb888(blob[16 + top_bytes:], bot_w, bot_h)
    top_img = Image.frombytes('RGB', (top_w, top_h), top_rgb)
    bot_img = Image.frombytes('RGB', (bot_w, bot_h), bot_rgb)

    stem = label or raw_path.stem
    top_png = out_dir / f'{stem}_top.png'
    bot_png = out_dir / f'{stem}_bot.png'
    both_png = out_dir / f'{stem}.png'
    top_img.save(top_png)
    bot_img.save(bot_png)

    combined = Image.new('RGB', (max(top_w, bot_w), top_h + bot_h), (0, 0, 0))
    combined.paste(top_img, ((combined.width - top_w) // 2, 0))
    combined.paste(bot_img, ((combined.width - bot_w) // 2, top_h))
    combined.save(both_png)
    return {
        'label': stem,
        'game_frame': game_frame,
        'top': str(top_png),
        'bottom': str(bot_png),
        'both': str(both_png),
    }


def build_contact_sheet(
    decoded_shots: list[dict],
    dest: Path,
    *,
    crop: str = 'both',
    cols: int = 4,
) -> Path | None:
    if not decoded_shots:
        return None
    from PIL import Image, ImageDraw

    key = 'top' if crop == 'top' else ('bottom' if crop == 'bottom' else 'both')
    paths = [(s['label'], Path(s[key])) for s in decoded_shots if Path(s[key]).is_file()]
    if not paths:
        return None
    with Image.open(paths[0][1]) as sample:
        tw, th = sample.size
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * th), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, p) in enumerate(paths):
        with Image.open(p) as im:
            tile = im.convert('RGB')
            if tile.size != (tw, th):
                tile = tile.resize((tw, th))
        r, c = divmod(idx, cols)
        sheet.paste(tile, (c * tw, r * th))
        draw.rectangle([c * tw, r * th, c * tw + max(90, len(label) * 7 + 10), r * th + 16], fill=(0, 0, 0))
        draw.text((c * tw + 4, r * th + 2), label, fill=(255, 255, 0))
    sheet.save(dest)
    return dest


# ---------------------------------------------------------------------------
# Target build sync, safe replay-dir isolation, & log telemetry
# ---------------------------------------------------------------------------

def ensure_debug_cxi(target: dict) -> Path:
    """Build or refresh standalone debug .cxi via makerom if ELF, RomFS, or 3D banner changed."""
    import build_cia

    cxi: Path = target['cxi']
    elf: Path = target['elf']
    cia_dir: Path = target['cia_dir']
    stem: str = target['cia_stem']
    if not elf.is_file():
        raise FileNotFoundError(
            f'Debug ELF not built: {elf}\n'
            f'Build it with: python3 tools/port/build_sdk.py --compat boundless-b2 --debug'
        )
    if not cia_dir.is_dir():
        common = build_cia._common_repo_root()
        if common is not None:
            try:
                rel = cia_dir.resolve().relative_to(ROOT.resolve())
                fallback = common / rel
                if fallback.is_dir():
                    cia_dir = fallback
            except ValueError:
                pass
    rsf = cia_dir / f'{stem}.rsf'
    smdh = cia_dir / f'{stem}.smdh'
    makerom = build_cia.find_tool('makerom') or (BUILD / 'cia-tools/bin/makerom')
    for dep in (rsf, smdh, makerom):
        if not dep.is_file():
            raise FileNotFoundError(f'Missing debug CXI prerequisite: {dep}')

    compat_id = target.get('compat')
    if compat_id:
        build_cia.verify_staged_compat_romfs(cia_dir, compat_id)

    report_path = cia_dir / 'report.json'
    report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.is_file() else {}
    game = report.get('game_id') or ('white2' if 'white2' in stem else 'black2')
    variant_id = report.get('variant_id') or stem
    cxi.parent.mkdir(parents=True, exist_ok=True)
    bnr, _ = build_cia.ensure_fresh_banner(
        cia_dir,
        cxi.parent,
        stem=stem,
        game=game,
        variant_id=variant_id,
        report=report,
    )

    deps = [elf, rsf, smdh, bnr]
    if cxi.is_file() and all(cxi.stat().st_mtime_ns >= d.stat().st_mtime_ns for d in deps):
        return cxi

    lock_path = cxi.with_suffix('.cxi.lock')
    with lock_path.open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if cxi.is_file() and all(cxi.stat().st_mtime_ns >= d.stat().st_mtime_ns for d in deps):
            return cxi
        fd, tmp_name = tempfile.mkstemp(prefix=f'.{cxi.name}.', suffix='.tmp', dir=cxi.parent)
        os.close(fd)
        tmp = Path(tmp_name)
        tmp.unlink(missing_ok=True)
        try:
            subprocess.run(
                [
                    str(makerom), '-f', 'ncch', '-o', str(tmp.resolve()),
                    '-target', 't', '-exefslogo',
                    '-rsf', str(rsf.resolve()), '-elf', str(elf.resolve()),
                    '-icon', str(smdh.resolve()), '-banner', str(bnr.resolve()),
                ],
                cwd=cia_dir,
                check=True,
            )
            tmp.replace(cxi)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    return cxi


@contextmanager
def preserve_replay_dir(replay_dir: Path, backup_dir: Path):
    """Snapshot and restore `<sd_dir>/replay/` control files, refusing symlinks."""
    replay_dir.mkdir(parents=True, exist_ok=True)
    backup_dir.mkdir(parents=True, exist_ok=True)
    for name in REPLAY_CONTROL_FILES:
        p = replay_dir / name
        if p.is_symlink() or (p.exists() and not p.is_file()):
            raise ValueError(f'replay file must be a regular file (refusing symlink): {p}')
    for name in REPLAY_CONTROL_FILES:
        p = replay_dir / name
        if p.exists():
            shutil.copy2(p, backup_dir / name)
    try:
        yield
    finally:
        for raw in replay_dir.glob('shot_*.raw'):
            raw.unlink(missing_ok=True)
        for name in REPLAY_CONTROL_FILES:
            p = replay_dir / name
            b = backup_dir / name
            if b.exists():
                shutil.copy2(b, p)
            else:
                p.unlink(missing_ok=True)


def parse_otel_telemetry(otel_text: str) -> dict:
    """Extract overlays, captures, shots, FPS/perf metrics, spans, and fatal markers from OTLP/JSON telemetry."""
    parsed = otel_tool.parse_otel_telemetry(otel_text)
    return {k: v for k, v in parsed.items() if not k.startswith('_')}


def evaluate_assertions(assertions: dict, otel_text: str, telemetry: dict, decoded_shots: list[dict]) -> list[str]:
    """Return list of human-readable failure messages (empty means PASS)."""
    failures: list[str] = []
    searchable = otel_tool.extract_searchable_log_text(otel_text)
    for needle in assertions.get('must_contain', []):
        if needle not in searchable and needle not in otel_text:
            failures.append(f'telemetry missing required text: {needle!r}')
    for needle in assertions.get('must_not_contain', []):
        if needle in searchable:
            failures.append(f'telemetry contained forbidden text: {needle!r}')
    for ov, min_count in assertions.get('min_overlays', {}).items():
        actual = telemetry['overlay_counts'].get(ov, 0)
        if actual < int(min_count):
            failures.append(f'overlay {ov} loaded {actual}x (expected >= {min_count})')
    if 'min_display_fps_p50' in assertions:
        dfps = telemetry['display_fps']
        if not dfps or dfps['p50'] < float(assertions['min_display_fps_p50']):
            failures.append(f'display FPS p50 {dfps} < {assertions["min_display_fps_p50"]}')
    if 'min_game_fps_max' in assertions:
        gfps = telemetry['game_fps']
        if not gfps or gfps['max'] < float(assertions['min_game_fps_max']):
            failures.append(f'game FPS max {gfps} < {assertions["min_game_fps_max"]}')
    if 'max_underruns' in assertions:
        if telemetry['sound_underruns_total'] > int(assertions['max_underruns']):
            failures.append(
                f'sound underruns {telemetry["sound_underruns_total"]} > {assertions["max_underruns"]}'
            )
    if assertions.get('black_wipe_edges'):
        from PIL import Image, ImageStat
        dark_frames = 0
        for shot in decoded_shots:
            with Image.open(shot['top']) as image:
                gray = image.convert('L')
            # Exclude the FPS counter and outside edge of the ZL streaks.
            def luminance(left, right):
                return ImageStat.Stat(gray.crop((left, 12, right, 228))).mean[0]
            if luminance(42, 358) < 3:
                dark_frames += 1
                if max(luminance(5, 38), luminance(362, 395)) > 22:
                    failures.append(f"bright margin during black wipe at frame {shot['game_frame']}")
        if not dark_frames:
            failures.append('missed the black portion of the encounter wipe')
    if 'min_shots' in assertions and len(decoded_shots) < int(assertions['min_shots']):
        failures.append(f'captured {len(decoded_shots)} shots (expected >= {assertions["min_shots"]})')
    if assertions.get('no_fatal', True) and telemetry['fatal_lines']:
        failures.append(f'fatal log lines detected: {telemetry["fatal_lines"][:3]}')
    return failures


# ---------------------------------------------------------------------------
# Scenario execution (100% hidden/background, zero keyboard input!)
# ---------------------------------------------------------------------------

def load_scenarios(path: Path = SCENARIOS_PATH) -> dict:
    if not path.is_file():
        return {'schema': 1, 'scenarios': {}}
    return json.loads(path.read_text())


def _allocate_replay_out_dir(name: str, out_dir: Path | None = None) -> Path:
    """Create a collision-free output directory even when parallel runs start in the same second."""
    if out_dir is not None:
        resolved = Path(out_dir).resolve()
        resolved.mkdir(parents=True, exist_ok=True)
        return resolved
    replays_root = BUILD / 'replays'
    replays_root.mkdir(parents=True, exist_ok=True)
    slug = validate_slug(name)
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    base = replays_root / f'{stamp}-{slug}'
    try:
        base.mkdir(parents=True, exist_ok=False)
        return base.resolve()
    except FileExistsError:
        for _ in range(32):
            candidate = replays_root / f'{stamp}-{slug}-{os.getpid()}-{secrets.token_hex(2)}'
            try:
                candidate.mkdir(parents=True, exist_ok=False)
                return candidate.resolve()
            except FileExistsError:
                continue
        raise


def run_script_scenario(
    name: str,
    scenario: dict,
    *,
    save_override: str | None = None,
    target_override: str | None = None,
    binary_override: Path | None = None,
    out_dir: Path | None = None,
    hidden: bool | None = None,
    window_mode: str | None = None,
    window_scale: float | None = None,
    collection_dir: Path = COLLECTION_DIR,
    keep_sandbox: bool | None = None,
) -> dict:
    mode = run_azahar_test.resolve_window_mode(window_mode=window_mode, hidden=hidden)
    save_ref = save_override or scenario.get('save')
    if not save_ref:
        raise ValueError(f'scenario {name!r} needs a save (pass --save <id_or_path>)')
    save_path, save_entry = resolve_save(save_ref, collection_dir)
    save_conditions_summary: dict | None = None
    temp_conditioned_dir: tempfile.TemporaryDirectory | None = None
    conditioned_settings_bin: bytes | None = None
    conditioned_options_text: str | None = None

    # Auto-load any sidecar <slug>.settings.bin registered with the catalog save
    if save_entry.get('settings_bin'):
        sidecar = collection_dir / save_entry['settings_bin']
        if sidecar.is_file():
            conditioned_settings_bin = sidecar.read_bytes()

    effective_conditions = dict(scenario.get('save_conditions') or {})
    if scenario.get('settings'):
        merged_s = dict(effective_conditions.get('settings') or {})
        merged_s.update(scenario['settings'])
        effective_conditions['settings'] = merged_s

    if effective_conditions:
        temp_conditioned_dir = tempfile.TemporaryDirectory(prefix='bw2-cond-sav-')
        cond_bytes, save_conditions_summary = save_factory.apply_conditions(
            save_path.read_bytes(), effective_conditions
        )
        cond_path = Path(temp_conditioned_dir.name) / 'conditioned.sav'
        cond_path.write_bytes(cond_bytes)
        save_path = cond_path
        if save_conditions_summary.get('settings_bin_hex'):
            conditioned_settings_bin = bytes.fromhex(save_conditions_summary['settings_bin_hex'])
        if save_conditions_summary.get('options_text'):
            conditioned_options_text = save_conditions_summary['options_text']
    target_name = target_override or scenario.get('target') or save_entry.get('variant') or 'boundless-b2-debug'
    if target_name not in TARGETS:
        raise ValueError(f'unknown target {target_name!r}; choose from {", ".join(sorted(TARGETS))}')
    target = TARGETS[target_name]

    expected_sz = target['expected_save_size']
    if save_path.stat().st_size != expected_sz:
        raise ValueError(
            f'save {save_ref!r} is {save_path.stat().st_size} bytes, but target {target_name!r} expects {expected_sz}'
        )

    if binary_override is not None:
        binary = Path(binary_override).resolve()
        if not binary.is_file():
            raise FileNotFoundError(f'binary override not found: {binary}')
    elif target['kind'] == 'debug-cxi':
        binary = ensure_debug_cxi(target).resolve()
    else:
        binary = target['binary'].resolve()
        if not binary.is_file():
            raise FileNotFoundError(f'target debug binary not built: {binary}')

    if 'script_file' in scenario:
        script_text = (SCENARIOS_PATH.parent / scenario['script_file']).read_text()
        shots_text = 'done\n'
        shot_labels: dict[int, str] = {}
    else:
        script_text, shots_text, shot_labels = compile_script_and_shots(scenario['steps'])

    profile_rel = target['profile_rel']
    live_sd_dir: Path = target['sd_dir']
    live_save_path = live_sd_dir / 'save.sav'
    live_save_before = sha256_bytes(live_save_path.read_bytes()) if live_save_path.is_file() else None

    out_dir = _allocate_replay_out_dir(name, out_dir=out_dir)

    timeout = int(scenario.get('timeout', 180))
    until_marker = scenario.get('until', '[script] done')
    started = time.monotonic()
    error_msg = None
    decoded_shots: list[dict] = []
    sheet_path: Path | None = None

    # Each run gets its own isolated XDG Azahar sandbox (private config, SDMC, NAND, log,
    # sysdata, shaders) and PID-scoped process lifecycle so parallel agents never collide.
    with run_azahar_test.azahar_sandbox(
        profile_rel=profile_rel,
        window_scale=window_scale,
        keep=keep_sandbox,
    ) as sandbox:
        replay_dir = sandbox.replay_dir(profile_rel)
        otel_path = replay_dir / 'telemetry.otel.jsonl'
        shutil.copy2(save_path, replay_dir / 'save.sav')
        (replay_dir / 'input-script.txt').write_text(script_text)
        (replay_dir / 'shots.txt').write_text(shots_text)
        (replay_dir / 'remaster.txt').write_text(
            scenario.get('remaster_text', 'filter nearest\nwide on\n')
        )
        if conditioned_settings_bin is not None:
            (replay_dir / 'settings.bin').write_bytes(conditioned_settings_bin)
        merged_options = scenario.get('options_text', 'smooth3d 2\n')
        if conditioned_options_text:
            merged_options = merged_options.rstrip('\n') + '\n' + conditioned_options_text
        (replay_dir / 'options.txt').write_text(merged_options)
        if scenario.get('clock'):
            (replay_dir / 'clock.txt').write_text(scenario['clock'] + '\n')

        # Archive exact inputs into out_dir
        (out_dir / 'input-script.txt').write_text(script_text)
        (out_dir / 'shots.txt').write_text(shots_text)

        print(
            f'Running {name} ({target_name}, save={save_entry["id"]}, '
            f'{mode}, isolated sandbox, zero-keyboard)...',
            flush=True,
        )
        try:
            with run_azahar_test.launched_azahar(
                binary,
                window_mode=mode,
                env=sandbox.env,
            ) as pid:
                run_azahar_test.wait_for_log_marker(
                    pid,
                    otel_path,
                    until_marker.encode(),
                    timeout,
                    previous=None,
                )
        except Exception as exc:
            error_msg = f'{type(exc).__name__}: {exc}'
        if otel_path.is_file():
            shutil.copy2(otel_path, out_dir / 'telemetry.otel.jsonl')
        for raw in sorted(replay_dir.glob('shot_*.raw')):
            m = re.fullmatch(r'shot_(\d+)\.raw', raw.name)
            lbl = shot_labels.get(int(m.group(1))) if m else 'done'
            try:
                decoded_shots.append(decode_shot_raw(raw, out_dir, label=lbl))
            except Exception as exc:
                error_msg = error_msg or f'shot decode failed ({raw.name}): {exc}'

    live_save_after = sha256_bytes(live_save_path.read_bytes()) if live_save_path.is_file() else None
    if live_save_before != live_save_after:
        raise RuntimeError('live profile save changed during isolated replay!')

    if decoded_shots and scenario.get('sheet', True):
        sheet_path = build_contact_sheet(
            decoded_shots,
            out_dir / 'sheet.png',
            crop=scenario.get('crop', 'both'),
            cols=int(scenario.get('cols', 4)),
        )

    otel_text = (
        (out_dir / 'telemetry.otel.jsonl').read_text(errors='ignore')
        if (out_dir / 'telemetry.otel.jsonl').is_file()
        else ''
    )
    telemetry = parse_otel_telemetry(otel_text)
    failures = evaluate_assertions(scenario.get('assert', {}), otel_text, telemetry, decoded_shots)
    if error_msg:
        failures.insert(0, error_msg)

    report = {
        'scenario': name,
        'target': target_name,
        'binary': str(binary),
        'hidden': mode == 'hidden',
        'window_mode': mode,
        'isolated_sandbox': True,
        'save': {
            'id': save_entry['id'],
            'sha256': save_entry['sha256'],
            'zone_name': save_entry.get('zone_name'),
            'size_bytes': save_entry['size_bytes'],
        },
        'duration_sec': round(time.monotonic() - started, 2),
        'shots': decoded_shots,
        'sheet': str(sheet_path) if sheet_path else None,
        'telemetry': telemetry,
        'failures': failures,
        'result': 'pass' if not failures else 'fail',
        'output_dir': str(out_dir),
    }
    if save_conditions_summary is not None:
        report['save_conditions'] = save_conditions_summary
    (out_dir / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    if temp_conditioned_dir is not None:
        temp_conditioned_dir.cleanup()
    return report


def run_widescreen_route(
    route_name: str,
    *,
    save_override: str | None = None,
    out_dir: Path | None = None,
    hidden: bool | None = None,
    window_mode: str | None = None,
    window_scale: float | None = None,
    collection_dir: Path = COLLECTION_DIR,
) -> dict:
    """Run any existing tests/replays/widescreen/ route completely hidden via in-emulator shots."""
    mode = run_azahar_test.resolve_window_mode(window_mode=window_mode, hidden=hidden)
    fixtures = json.loads(WIDESCREEN_FIXTURES_PATH.read_text())
    if route_name not in fixtures['routes']:
        raise ValueError(f'unknown widescreen route {route_name!r}')
    route = fixtures['routes'][route_name]
    expected_sha = route.get('save_sha256') or fixtures['save_sha256']

    if save_override:
        save_ref = save_override
    else:
        catalog = load_catalog(collection_dir / 'catalog.json')
        matches = [e for e in catalog['saves'].values() if e['sha256'] == expected_sha]
        if not matches:
            raise FileNotFoundError(
                f'no save in {collection_dir / "catalog.json"} matches sha256 {expected_sha[:12]}... '
                f'for widescreen:{route_name} (add it with "saves add" or pass --save)'
            )
        save_ref = matches[0]['id']

    scenario = {
        'save': save_ref,
        'target': 'black2-debug',
        'script_file': f'widescreen/{route["script"]}',
        'clock': route.get('clock') or fixtures['clock'],
        'crop': 'both',
        'assert': {'no_fatal': True, 'min_shots': 1},
    }
    return run_script_scenario(
        f'widescreen-{route_name}',
        scenario,
        save_override=save_override,
        target_override='black2-debug',
        out_dir=out_dir,
        window_mode=mode,
        window_scale=window_scale,
        collection_dir=collection_dir,
    )


# ---------------------------------------------------------------------------
# CLI formatting & subcommands
# ---------------------------------------------------------------------------

def print_report_summary(report: dict) -> None:
    status = report['result'].upper()
    tel = report.get('telemetry', {})
    dfps = tel.get('display_fps')
    gfps = tel.get('game_fps')
    dfps_s = f"display p50={dfps['p50']} (min={dfps['min']})" if dfps else 'display n/a'
    gfps_s = f"game max={gfps['max']} p50={gfps['p50']}" if gfps else 'game n/a'
    print(f"[{status}] {report['scenario']} ({report.get('duration_sec', '?')}s) -> {report['output_dir']}")
    print(f"  perf: {dfps_s} | {gfps_s} | underruns={tel.get('sound_underruns_total', 0)} | shots={len(report.get('shots', []))}")
    if tel.get('captures'):
        print(f"  captures: {len(tel['captures'])} ({tel['captures'][-1]})")
    if report.get('sheet'):
        print(f"  sheet: {report['sheet']}")
    for fail in report.get('failures', []):
        print(f"  FAIL: {fail}")


def cmd_saves(args: argparse.Namespace) -> int:
    if args.saves_cmd == 'bootstrap':
        added = bootstrap_save_collection()
        print(f'Bootstrapped {len(added)} save(s) into {COLLECTION_DIR}')
        for e in added:
            print(f"  + {e['id']:28s} {e['size_bytes']//1024:4d}K  {e['zone_name']}  tags={','.join(e['tags'])}")
        return 0
    if args.saves_cmd == 'list':
        catalog = load_catalog()
        entries = list(catalog['saves'].values())
        if args.variant:
            entries = [e for e in entries if e['variant'] == args.variant]
        if args.tag:
            entries = [e for e in entries if args.tag in e.get('tags', [])]
        if args.json:
            print(json.dumps(entries, indent=2))
            return 0
        if not entries:
            print('Save collection is empty. Run: python3 tools/port/replay_harness.py saves bootstrap')
            return 0
        print(f"{'ID':28s} {'SIZE':>5s} {'VARIANT':20s} {'ZONE':24s} {'SHA256':12s} TAGS")
        for e in sorted(entries, key=lambda x: x['id']):
            print(
                f"{e['id']:28s} {e['size_bytes']//1024:4d}K {e['variant']:20s} "
                f"{(e.get('zone_name') or '-'):24s} {e['sha256'][:12]} {','.join(e.get('tags', []))}"
            )
        return 0
    if args.saves_cmd == 'add':
        tags = args.tags.split(',') if args.tags else []
        entry = add_save_to_collection(
            args.path,
            args.id,
            variant=args.variant,
            tags=tags,
            description=args.desc or '',
            force=args.force,
        )
        print(json.dumps(entry, indent=2))
        return 0
    if args.saves_cmd == 'pull-nsa':
        tags = args.tags.split(',') if args.tags else ['nsa', '3ds']
        entry = pull_save_from_nsa(
            args.id,
            host=args.host,
            save_dir=args.save_dir,
            variant=args.variant,
            tags=tags,
            description=args.desc or '',
            force=args.force,
        )
        print(json.dumps(entry, indent=2))
        return 0
    if args.saves_cmd == 'inspect':
        path, entry = resolve_save(args.target)
        meta = inspect_save_bytes(path.read_bytes())
        print(json.dumps({'path': str(path), 'catalog_id': entry.get('id'), **meta}, indent=2))
        return 0
    if args.saves_cmd == 'derive':
        import make_replay_scene

        src_path, src_entry = resolve_save(args.source)
        _, names, gimmicks = make_replay_scene.pinned_metadata()
        if args.zone not in names:
            raise ValueError(f'unknown zone {args.zone!r}')
        derived = make_replay_scene.derive_scene(
            src_path.read_bytes(), names[args.zone], gimmicks.get(args.zone, -1), args.tile_x, args.tile_z
        )
        with tempfile.NamedTemporaryFile(suffix='.sav', delete=False) as tmp:
            tmp.write(derived)
            tmp_path = Path(tmp.name)
        try:
            tags = (args.tags.split(',') if args.tags else []) + ['synthetic']
            entry = add_save_to_collection(
                tmp_path,
                args.id,
                variant=src_entry.get('variant'),
                tags=tags,
                description=args.desc or f'Derived from {src_entry["id"]} at {args.zone} ({args.tile_x},{args.tile_z})',
                source_label=f'derived:{src_entry["id"]}:{args.zone}:{args.tile_x},{args.tile_z}',
                force=args.force,
            )
            print(json.dumps(entry, indent=2))
        finally:
            tmp_path.unlink(missing_ok=True)
        return 0
    if args.saves_cmd == 'presets':
        for pname, spec in sorted(save_factory.PRESETS.items()):
            print(f"  • {pname:20s} — {spec['description']}")
        return 0
    if args.saves_cmd == 'settings':
        print(settings_registry.format_settings_catalog())
        return 0
    if args.saves_cmd == 'make':
        src_path, _ = resolve_save(args.base_save)
        cond = save_factory.conditions_from_args(args)
        if not cond:
            raise ValueError('saves make requires at least one condition flag, --set, or --preset')
        out_bytes, summary = save_factory.apply_conditions(src_path.read_bytes(), cond)
        with tempfile.TemporaryDirectory(prefix='bw2-factory-') as td:
            tmp_sav = Path(td) / f'{args.id}.sav'
            tmp_sav.write_bytes(out_bytes)
            tags = [t.strip() for t in (args.tags or 'synthetic,factory').split(',') if t.strip()]
            desc = args.desc or f"Factory save from {args.base_save}: {', '.join(summary['applied'][:6])}"
            variant = args.variant or ('boundless-b2-debug' if summary['schema'] == 'bw2-boundless-1m' else 'black2-debug')
            entry = add_save_to_collection(
                tmp_sav,
                args.id,
                variant=variant,
                tags=tags,
                description=desc,
                force=args.force,
                source_label=f'factory:{args.base_save}',
            )
            if summary.get('settings_bin_hex'):
                sbin_name = f'{args.id}.settings.bin'
                (COLLECTION_DIR / sbin_name).write_bytes(bytes.fromhex(summary['settings_bin_hex']))
                catalog = load_catalog()
                catalog['saves'][args.id]['settings_bin'] = sbin_name
                catalog['saves'][args.id]['port_settings'] = summary.get('port_settings', {})
                save_catalog(catalog)
        print(f"Created save {args.id!r} ({summary['schema']}, sha256={summary['sha256'][:12]}) -> {COLLECTION_DIR / entry['file']}")
        for note in summary['applied']:
            print(f"  + {note}")
        if summary.get('has_settings_bin'):
            print(f"  + sidecar 3DS settings.bin -> {COLLECTION_DIR / (args.id + '.settings.bin')}")
        print(f"  sealed: banks={summary['banks_sealed']}, dexext_slots={summary['dexext_slots_resigned']}")
        return 0
    if args.saves_cmd == 'remove':
        catalog = load_catalog()
        if args.id not in catalog['saves']:
            raise KeyError(f'unknown save id: {args.id!r}')
        entry = catalog['saves'].pop(args.id)
        (COLLECTION_DIR / entry['file']).unlink(missing_ok=True)
        save_catalog(catalog)
        print(f'Removed save {args.id!r}')
        return 0
    return 1


def cmd_saves_add_programmatic(
    *,
    slug: str,
    src_path: Path,
    variant: str,
    tags: list[str],
    description: str,
    force: bool = True,
) -> dict:
    return add_save_to_collection(
        src_path,
        slug,
        variant=variant,
        tags=tags,
        description=description,
        force=force,
    )


def cmd_scenarios(args: argparse.Namespace) -> int:
    data = load_scenarios()
    scenarios = data.get('scenarios', {})
    print(f"{'SCENARIO':30s} {'SAVE':26s} {'TARGET':20s} TAGS")
    for name, sc in sorted(scenarios.items()):
        if args.tag and args.tag not in sc.get('tags', []):
            continue
        print(
            f"{name:30s} {(sc.get('save') or '-'):26s} "
            f"{(sc.get('target') or 'auto'):20s} {','.join(sc.get('tags', []))}"
        )
    if args.include_widescreen and WIDESCREEN_FIXTURES_PATH.is_file():
        ws = json.loads(WIDESCREEN_FIXTURES_PATH.read_text())
        for rname in sorted(ws.get('routes', {})):
            print(f"{'widescreen:' + rname:30s} {'(by sha256)':26s} {'black2-debug':20s} widescreen")
    return 0


def _window_mode_from_args(args: argparse.Namespace) -> str:
    if getattr(args, 'window_mode', None):
        return args.window_mode
    if getattr(args, 'visible', False):
        return 'visible'
    if getattr(args, 'background', False):
        return 'background'
    return run_azahar_test.DEFAULT_WINDOW_MODE


def cmd_run(args: argparse.Namespace) -> int:
    data = load_scenarios()
    scenarios = data.get('scenarios', {})
    to_run: list[str] = []
    if args.tag:
        to_run = [k for k, v in sorted(scenarios.items()) if args.tag in v.get('tags', [])]
        if not to_run:
            raise ValueError(f'no scenarios matched tag {args.tag!r}')
    elif args.name == 'all':
        to_run = sorted(scenarios.keys())
    elif args.name:
        to_run = [args.name]
    else:
        raise ValueError('specify a scenario name, "all", or --tag <tag>')

    mode = _window_mode_from_args(args)
    failed = 0
    for name in to_run:
        if name.startswith('widescreen:'):
            rep = run_widescreen_route(
                name.split(':', 1)[1],
                save_override=args.save,
                out_dir=args.out if len(to_run) == 1 else None,
                window_mode=mode,
                window_scale=args.window_scale,
            )
        else:
            if name not in scenarios:
                raise KeyError(f'unknown scenario {name!r} (run "scenarios list" to see available ones)')
            rep = run_script_scenario(
                name,
                scenarios[name],
                save_override=args.save,
                target_override=args.target,
                out_dir=args.out if len(to_run) == 1 else None,
                window_mode=mode,
                window_scale=args.window_scale,
            )
        print_report_summary(rep)
        if rep['result'] != 'pass':
            failed += 1
    return 1 if failed else 0


def cmd_adhoc(args: argparse.Namespace) -> int:
    steps: list[dict] = []
    if args.boot_continue:
        # Deterministic boot through FMV -> Title -> Continue -> C-Gear into overworld
        steps.extend([
            {'wait': 300, 'zl': True},
            {'tap': 'A', 'frames': 8, 'gap': 150, 'repeat': 8, 'zl': True},
            {'wait': 120, 'zl': False},
        ])
    if args.keys:
        steps.extend(parse_adhoc_script_keys(args.keys, zl=args.zl))
    if not steps:
        steps.append({'wait': 120})
    steps.append({'shot_done': True})

    cond = save_factory.conditions_from_args(args)
    scenario = {
        'save': args.save,
        'target': args.target,
        'steps': steps,
        'crop': args.crop,
        'sheet': args.sheet,
        'assert': {'no_fatal': True, 'min_shots': 1},
    }
    if args.remaster:
        # (remaster.txt as given, e.g. 'filter xbrz\nwide on' for the console's default 2D filter)
        scenario['remaster_text'] = args.remaster.replace('\\n', '\n').rstrip('\n') + '\n'
    if cond:
        scenario['save_conditions'] = cond
    rep = run_script_scenario(
        args.name or 'adhoc',
        scenario,
        save_override=args.save,
        target_override=args.target,
        out_dir=args.out,
        window_mode=_window_mode_from_args(args),
        window_scale=args.window_scale,
        keep_sandbox=True if args.keep_sandbox else None,
    )
    print_report_summary(rep)
    return 0 if rep['result'] == 'pass' else 1


def cmd_report(args: argparse.Namespace) -> int:
    report_path = args.run_dir / 'report.json'
    if not report_path.is_file():
        raise FileNotFoundError(f'no report.json in {args.run_dir}')
    print_report_summary(json.loads(report_path.read_text()))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_saves = sub.add_parser('saves', help='manage the local save collection')
    sub_s = p_saves.add_subparsers(dest='saves_cmd', required=True)
    sub_s.add_parser('bootstrap', help='import known local saves into build/save-collection/')
    p_sl = sub_s.add_parser('list', help='list saves in the collection')
    p_sl.add_argument('--variant')
    p_sl.add_argument('--tag')
    p_sl.add_argument('--json', action='store_true')

    p_sa = sub_s.add_parser('add', help='add a local .sav file into the collection')
    p_sa.add_argument('path', type=Path)
    p_sa.add_argument('--id', required=True)
    p_sa.add_argument('--variant')
    p_sa.add_argument('--tags', help='comma-separated tags')
    p_sa.add_argument('--desc', help='human description')
    p_sa.add_argument('--force', action='store_true')

    p_sp = sub_s.add_parser('pull-nsa', help='pull live save.sav from 3DS via NSA into collection')
    p_sp.add_argument('--id', required=True)
    p_sp.add_argument('--host', default='10.0.0.46:8080')
    p_sp.add_argument('--save-dir', default='boundless-b2')
    p_sp.add_argument('--variant')
    p_sp.add_argument('--tags')
    p_sp.add_argument('--desc')
    p_sp.add_argument('--force', action='store_true')

    p_si = sub_s.add_parser('inspect', help='inspect a save by catalog ID or file path')
    p_si.add_argument('target')

    p_sd = sub_s.add_parser('derive', help='derive a synthetic flat-ground zone save into the collection')
    p_sd.add_argument('source', help='source catalog ID or path (512 KiB retail save)')
    p_sd.add_argument('--id', required=True)
    p_sd.add_argument('--zone', required=True)
    p_sd.add_argument('--tile-x', required=True)
    p_sd.add_argument('--tile-z', required=True)
    p_sd.add_argument('--tags')
    p_sd.add_argument('--desc')
    p_sd.add_argument('--force', action='store_true')

    p_sr = sub_s.add_parser('remove', help='remove a save from the collection')
    p_sr.add_argument('id')

    sub_s.add_parser('presets', help='list built-in save_factory condition presets')
    sub_s.add_parser('settings', help='list all DS/Boundless save.sav & auto-discovered 3DS settings.bin keys')

    p_sm = sub_s.add_parser('make', help='mint a conditioned 512 KiB or 1 MiB test save into the collection')
    p_sm.add_argument('id', help='new catalog slug for the conditioned save')
    p_sm.add_argument('--from', dest='base_save', required=True, help='base save catalog ID or .sav path')
    p_sm.add_argument('--variant', default=None)
    p_sm.add_argument('--tags', default=None, help='comma-separated tags')
    p_sm.add_argument('--desc', default=None, help='human description')
    p_sm.add_argument('--force', action='store_true', help='overwrite existing slug')
    save_factory.add_condition_args(p_sm)

    p_sc = sub.add_parser('scenarios', help='list declarative replay scenarios')
    sub_sc = p_sc.add_subparsers(dest='sc_cmd', required=True)
    p_scl = sub_sc.add_parser('list', help='list available scenarios')
    p_scl.add_argument('--tag')
    p_scl.add_argument('--include-widescreen', action='store_true')

    p_run = sub.add_parser('run', help='run one scenario, "all", or all scenarios matching --tag')
    p_run.add_argument('name', nargs='?', help='scenario name, "all", or "widescreen:<route>"')
    p_run.add_argument('--tag', help='run all scenarios with this tag')
    p_run.add_argument('--save', help='override save (catalog ID or file path)')
    p_run.add_argument('--target', choices=sorted(TARGETS.keys()))
    p_run.add_argument('--out', type=Path, help='output directory')
    p_run_mode = p_run.add_mutually_exclusive_group()
    p_run_mode.add_argument(
        '--window-mode',
        choices=run_azahar_test.WINDOW_MODES,
        help='how to display Azahar: hidden (no window, default), background (unfocused window), or visible',
    )
    p_run_mode.add_argument('--hidden', action='store_true', help='run Azahar completely hidden with no visible window (default)')
    p_run_mode.add_argument('--background', action='store_true', help='run Azahar in a background window without stealing focus')
    p_run_mode.add_argument('--visible', action='store_true', help='show Azahar window instead of running hidden')
    p_run.add_argument('--window-scale', type=float, help='scale factor for the 3DS 400x480 dual-screen window')

    p_ad = sub.add_parser('adhoc', help='run a quick hidden one-off replay from any save in the collection')
    p_ad.add_argument('--save', required=True, help='catalog ID or file path')
    p_ad.add_argument('--target', choices=sorted(TARGETS.keys()))
    p_ad.add_argument('--name', default='adhoc')
    p_ad.add_argument('--boot-continue', action='store_true', default=True)
    p_ad.add_argument('--no-boot-continue', dest='boot_continue', action='store_false')
    p_ad.add_argument('--zl', action='store_true', help='hold ZL 4x fast-forward during --keys')
    p_ad.add_argument('--keep-sandbox', action='store_true',
                      help='keep the Azahar sandbox (its SD card: logs, dumps) after the run')
    p_ad.add_argument('--remaster', help='remaster.txt for the run (default "filter nearest\\nwide on"); '
                      'lines may be separated by a literal \\n')
    p_ad.add_argument('--keys', help='in-emulator script macro e.g. "UP:40,A*10,shot:menu"')
    p_ad.add_argument('--crop', choices=['top', 'bottom', 'both'], default='both')
    p_ad.add_argument('--sheet', action='store_true', default=True)
    p_ad.add_argument('--no-sheet', dest='sheet', action='store_false')
    p_ad.add_argument('--out', type=Path)
    p_ad_mode = p_ad.add_mutually_exclusive_group()
    p_ad_mode.add_argument(
        '--window-mode',
        choices=run_azahar_test.WINDOW_MODES,
        help='how to display Azahar: hidden (no window, default), background (unfocused window), or visible',
    )
    p_ad_mode.add_argument('--hidden', action='store_true', help='run Azahar completely hidden with no visible window (default)')
    p_ad_mode.add_argument('--background', action='store_true', help='run Azahar in a background window without stealing focus')
    p_ad_mode.add_argument('--visible', action='store_true', help='show Azahar window instead of running hidden')
    p_ad.add_argument('--window-scale', type=float, help='scale factor for the 3DS 400x480 dual-screen window')
    save_factory.add_condition_args(p_ad)

    p_rep = sub.add_parser('report', help='print summary from a finished replay run directory')
    p_rep.add_argument('run_dir', type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    signal.signal(signal.SIGTERM, lambda s, _f: sys.exit(128 + s))
    signal.signal(signal.SIGINT, lambda s, _f: sys.exit(128 + s))
    if args.cmd == 'saves':
        return cmd_saves(args)
    if args.cmd == 'scenarios':
        return cmd_scenarios(args)
    if args.cmd == 'run':
        return cmd_run(args)
    if args.cmd == 'adhoc':
        return cmd_adhoc(args)
    if args.cmd == 'report':
        return cmd_report(args)
    return 1


if __name__ == '__main__':
    sys.exit(main())
