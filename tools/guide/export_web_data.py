#!/usr/bin/env python3
"""Unified Strategy Guide Asset & Data Pipeline for the Svelte 5 + Vite PWA (`web/`).

Two modes:
  1. `export_from_builder(payload, ...)` — called directly by `tools/guide/build_full_guide.py`
     during a ROM build to encode WebP maps/sprites/icons, build binary sprite packs & lazy
     HTML/JSON chunks, write the compact committed ROM snapshot (`data/guide/guide_assets.zip`),
     and populate `web/` directly.
  2. `--unpack` (default CLI mode) — pure Python stdlib (zero Pillow / zero `.nds` ROM needed):
     unpacks `data/guide/guide_assets.zip` + `data/guide/rom_ani.bin` into `web/` on demand.
     Used by `make guide-pages`, `make web-dev`, and GitHub Actions CI.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import struct
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DEFAULT_SNAPSHOT = REPO / 'data' / 'guide' / 'guide_assets.zip'
DEFAULT_ROM_ANI = REPO / 'data' / 'guide' / 'rom_ani.bin'
DEFAULT_WEB = REPO / 'web'

PNG_DATA_URI_RE = re.compile(r'data:image/png;base64,([A-Za-z0-9+/=]+)')
SEC_TPL_OPEN_RE = re.compile(r'<template\s+class=["\']?sec-tpl["\']?\s*>')
TPL_TOKEN_RE = re.compile(r'<template\b|</template>')
ID_ATTR_RE = re.compile(r'\bid=["\']([^"\']+)["\']')
MAPS_META_INLINE_RE = re.compile(r"MAPS_META\['([^']+)'\]")

UI_EMOJI_MAP: dict[str, tuple[str, str]] = {
    '📘': ('brand', 'ui-ic-brand'),
    '🔴': ('pokeball', 'ui-ic-red'),
    '⚔': ('swords', 'ui-ic-red'),
    '📍': ('pin', 'ui-ic-red'),
    '⚡': ('bolt', 'ui-ic-gold'),
    '💎': ('mega', 'ui-ic-sky'),
    '🌿': ('leaf', 'ui-ic-emerald'),
    '🌱': ('leaf', 'ui-ic-emerald'),
    '🌸': ('leaf', 'ui-ic-violet'),
    '🌺': ('leaf', 'ui-ic-red'),
    '🍂': ('leaf', 'ui-ic-amber'),
    '🔥': ('flame', 'ui-ic-amber'),
    '☄': ('flame', 'ui-ic-amber'),
    '🗺': ('map', 'ui-ic-sky'),
    '🧭': ('compass', 'ui-ic-gold'),
    '✈': ('compass', 'ui-ic-sky'),
    '🌊': ('wave', 'ui-ic-sky'),
    '💡': ('bulb', 'ui-ic-gold'),
    '🧠': ('bulb', 'ui-ic-violet'),
    '🎒': ('bag', 'ui-ic-amber'),
    '🏆': ('trophy', 'ui-ic-gold'),
    '🎉': ('trophy', 'ui-ic-gold'),
    '🏅': ('badge', 'ui-ic-gold'),
    '🥇': ('crown', 'ui-ic-gold'),
    '🥈': ('badge', 'ui-ic-sky'),
    '🥉': ('badge', 'ui-ic-amber'),
    '👑': ('crown', 'ui-ic-gold'),
    '✨': ('sparkle', 'ui-ic-gold'),
    '🌟': ('sparkle', 'ui-ic-gold'),
    '🏛': ('landmark', ''),
    '🗼': ('landmark', ''),
    '🧬': ('dna', 'ui-ic-violet'),
    '🎁': ('gift', 'ui-ic-amber'),
    '🔮': ('orb', 'ui-ic-violet'),
    '🕸': ('orb', ''),
    '💊': ('med', 'ui-ic-emerald'),
    '☕': ('med', 'ui-ic-amber'),
    '📖': ('book', 'ui-ic-sky'),
    '🎯': ('target', 'ui-ic-red'),
    '🔒': ('lock', ''),
    '🔓': ('unlock', 'ui-ic-emerald'),
    '💿': ('tm', 'ui-ic-sky'),
    '💬': ('chat', ''),
    '💧': ('drop', 'ui-ic-sky'),
    '🤝': ('trade', 'ui-ic-emerald'),
    '🔄': ('trade', 'ui-ic-sky'),
    '🛒': ('mart', 'ui-ic-emerald'),
    '🏬': ('mart', 'ui-ic-sky'),
    '🏪': ('mart', 'ui-ic-sky'),
    '🗝': ('key', 'ui-ic-gold'),
    '🔑': ('key', 'ui-ic-gold'),
    '🏷': ('tag', ''),
    '🎟': ('tag', 'ui-ic-amber'),
    '📟': ('tag', ''),
    '🎲': ('tag', ''),
    '🔢': ('tag', ''),
    '🔎': ('search', ''),
    '🔍': ('search', ''),
    '🌌': ('legend', 'ui-ic-violet'),
    '🌳': ('grotto', 'ui-ic-emerald'),
    '📡': ('signal', 'ui-ic-emerald'),
    '🎓': ('school', 'ui-ic-sky'),
    '🎮': ('gamepad', ''),
    '🎚': ('sliders', ''),
    '✂': ('sliders', ''),
    '❄': ('snow', 'ui-ic-sky'),
    '🥚': ('egg', 'ui-ic-amber'),
    '⚠': ('warn', 'ui-ic-amber'),
    '🚧': ('warn', 'ui-ic-amber'),
    '🌍': ('globe', 'ui-ic-sky'),
    '🌐': ('globe', 'ui-ic-sky'),
    '👗': ('ribbon', 'ui-ic-violet'),
    '🎀': ('ribbon', 'ui-ic-violet'),
    '📲': ('install', ''),
    '⭐': ('legend', 'ui-ic-gold'),
    '📊': ('stats', 'ui-ic-sky'),
    '📈': ('stats', 'ui-ic-emerald'),
    '🛡': ('shield', 'ui-ic-sky'),
    '⚖': ('shield', ''),
    '🕒': ('clock', ''),
    '⏱': ('clock', 'ui-ic-sky'),
    '📅': ('calendar', 'ui-ic-sky'),
    '🗓': ('calendar', 'ui-ic-sky'),
    '💾': ('save', 'ui-ic-sky'),
    '🗄': ('save', ''),
    '💰': ('coins', 'ui-ic-gold'),
    '☀': ('sun', 'ui-ic-amber'),
    '🌙': ('moon', 'ui-ic-violet'),
    '☁': ('cloud', 'ui-ic-sky'),
    '🌦': ('cloud', 'ui-ic-sky'),
    '🌧': ('cloud', 'ui-ic-sky'),
    '🌪': ('wind', 'ui-ic-sky'),
    '⛵': ('ship', 'ui-ic-sky'),
    '🚢': ('ship', 'ui-ic-sky'),
    '⚓': ('ship', 'ui-ic-sky'),
    '⚙': ('gear', ''),
    '🧰': ('gear', ''),
    '👤': ('user', 'ui-ic-sky'),
    '🧢': ('user', 'ui-ic-red'),
    '👷': ('user', 'ui-ic-amber'),
    '🤡': ('user', 'ui-ic-violet'),
    '📦': ('box', 'ui-ic-amber'),
    '📂': ('box', 'ui-ic-amber'),
    '📸': ('camera', 'ui-ic-sky'),
    '📷': ('camera', 'ui-ic-sky'),
    '🖼': ('camera', 'ui-ic-violet'),
    '🎬': ('camera', ''),
    '📺': ('camera', ''),
    '🪟': ('camera', ''),
    '🗑': ('trash', 'ui-ic-red'),
    '🔗': ('link', 'ui-ic-sky'),
    '📋': ('clipboard', ''),
    '📜': ('clipboard', 'ui-ic-amber'),
    '👁': ('eye', 'ui-ic-sky'),
    '🪞': ('eye', 'ui-ic-violet'),
    '🎵': ('music', 'ui-ic-violet'),
    '🎭': ('music', 'ui-ic-violet'),
    '🎡': ('music', 'ui-ic-amber'),
    '🎢': ('music', 'ui-ic-amber'),
    '🏟': ('landmark', 'ui-ic-sky'),
    '🎣': ('hook', 'ui-ic-sky'),
    '💪': ('swords', 'ui-ic-amber'),
    '🏋': ('swords', 'ui-ic-amber'),
    '🥋': ('swords', 'ui-ic-red'),
    '🟢': ('dot', 'ui-ic-emerald'),
    '💚': ('dot', 'ui-ic-emerald'),
    '🟣': ('dot', 'ui-ic-violet'),
    '⏹': ('stop', 'ui-ic-red'),
    '🪨': ('mega', ''),
    '🏺': ('orb', 'ui-ic-amber'),
    '🕊': ('sparkle', 'ui-ic-sky'),
    '🪶': ('sparkle', 'ui-ic-amber'),
}
_UI_EMOJI_RE = re.compile('(' + '|'.join(re.escape(k) for k in UI_EMOJI_MAP) + ')\uFE0F?')
_HTML_TAG_SPLIT_RE = re.compile(r'(<(?:[^>"\']|"[^"]*"|\'[^\']*\')*>)')
_HTML_ELEM_TAG_RE = re.compile(r'<(/?)([a-zA-Z0-9-]+)([^>]*)>')
_HTML_VOID_TAGS = frozenset({
    'img', 'br', 'hr', 'input', 'meta', 'link', 'source',
    'col', 'area', 'base', 'embed', 'param', 'track', 'wbr',
})
_DIV_TOKEN_RE = re.compile(r'<div\b|</div>')
_STACK_OPEN_RE = re.compile(r'<div class="(atlas-stack|bt-stack|ch-tail-beats)">')
_CLASS_ATTR_RE = re.compile(r'\bclass="([^"]*)"')


def replace_ui_emojis(html: str) -> str:
    """Replace system UI emojis inside HTML text nodes with crisp on-brand SVG <use> icons,
    leaving HTML tags, attributes (title/alt/onclick/data-*), and JS untouched."""
    if not html:
        return html
    parts = _HTML_TAG_SPLIT_RE.split(html)
    for i in range(0, len(parts), 2):
        seg = parts[i]
        if not seg:
            continue
        if _UI_EMOJI_RE.search(seg):
            parts[i] = _UI_EMOJI_RE.sub(
                lambda m: (
                    f'<svg class="ui-ic{" " + UI_EMOJI_MAP[m.group(1)][1] if UI_EMOJI_MAP[m.group(1)][1] else ""}" '
                    f'aria-hidden="true"><use href="#ic-{UI_EMOJI_MAP[m.group(1)][0]}"/></svg>'
                ),
                seg,
            )
    return ''.join(parts)


def sha8(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()[:8]


def sha10(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def png_b64_to_webp(
    b64_str: str,
    *,
    max_dim: int | None = None,
    lossless: bool = True,
    quality: int = 92,
    method: int = 4,
) -> bytes:
    from PIL import Image

    raw = base64.b64decode(b64_str)
    im = Image.open(io.BytesIO(raw))
    if im.mode in ('P', 'LA') or 'transparency' in im.info:
        im = im.convert('RGBA')
    if max_dim and max(im.size) > max_dim:
        im = im.convert('RGBA')
        im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    if lossless:
        im.save(buf, format='WEBP', lossless=True, method=method)
    else:
        im.save(buf, format='WEBP', quality=quality, method=method)
    out = buf.getvalue()
    if max_dim and lossless and len(out) > 8192:
        buf_q = io.BytesIO()
        im.save(buf_q, format='WEBP', quality=quality, method=method)
        if buf_q.tell() < len(out):
            out = buf_q.getvalue()
    return out


def generate_pwa_icons(icons_dir: Path) -> None:
    """Render crisp supersampled Pokéball Collector's Edition PNG icons for PWA & iOS Home Screen."""
    from PIL import Image, ImageDraw

    icons_dir.mkdir(parents=True, exist_ok=True)

    def _render(size: int, maskable: bool = False, solid_bg: bool = True):
        ss = 4  # 4x supersampling for crisp anti-aliased edges
        S = size * ss
        bg = (11, 15, 25, 255) if solid_bg else (0, 0, 0, 0)
        img = Image.new('RGBA', (S, S), bg)
        d = ImageDraw.Draw(img)

        # Outer subtle gold accent ring (for standard/iOS icons) or generous safe-zone padding (maskable)
        pad = int(S * (0.20 if maskable else 0.10))
        x0, y0, x1, y1 = pad, pad, S - pad, S - pad
        cx, cy = S // 2, S // 2
        r = (x1 - x0) // 2

        # Outer dark rim
        rim = max(2, int(r * 0.08))
        d.ellipse([x0 - rim, y0 - rim, x1 + rim, y1 + rim], fill=(15, 23, 42, 255), outline=(245, 158, 11, 255), width=max(2, int(S * 0.014)))

        # Top crimson hemisphere & bottom off-white hemisphere
        d.pieslice([x0, y0, x1, y1], 180, 360, fill=(225, 29, 72, 255))
        d.pieslice([x0, y0, x1, y1], 0, 180, fill=(248, 250, 252, 255))

        # Subtle highlight arc on top hemisphere
        hi_pad = int(r * 0.16)
        d.arc([x0 + hi_pad, y0 + hi_pad, x1 - hi_pad, y1 - hi_pad], 200, 340, fill=(251, 113, 133, 180), width=max(2, int(r * 0.07)))

        # Center band
        band_h = max(4, int(r * 0.18))
        d.rectangle([x0 - rim // 2, cy - band_h // 2, x1 + rim // 2, cy + band_h // 2], fill=(15, 23, 42, 255))

        # Center button outer dark ring + inner white button + subtle sky glow
        br_out = int(r * 0.30)
        br_in = int(r * 0.18)
        br_dot = int(r * 0.09)
        d.ellipse([cx - br_out, cy - br_out, cx + br_out, cy + br_out], fill=(15, 23, 42, 255))
        d.ellipse([cx - br_in, cy - br_in, cx + br_in, cy + br_in], fill=(248, 250, 252, 255))
        d.ellipse([cx - br_dot, cy - br_dot, cx + br_dot, cy + br_dot], outline=(56, 189, 248, 220), width=max(2, int(S * 0.01)))

        return img.resize((size, size), Image.Resampling.LANCZOS)

    _render(192, maskable=False).save(icons_dir / 'icon-192.png', format='PNG', optimize=True)
    _render(512, maskable=False).save(icons_dir / 'icon-512.png', format='PNG', optimize=True)
    _render(512, maskable=True).save(icons_dir / 'icon-512-maskable.png', format='PNG', optimize=True)
    _render(180, maskable=False, solid_bg=True).save(icons_dir / 'apple-touch-icon.png', format='PNG', optimize=True)


def write_webp_batch(items: list[tuple[str, str, Path, int | None]], workers: int) -> tuple[int, int]:
    png_tot = 0
    webp_tot = 0

    def _work(item: tuple[str, str, Path, int | None]) -> tuple[int, int]:
        _k, uri, dest, max_dim = item
        b64 = uri.split(',', 1)[1] if ',' in uri else uri
        raw_len = len(base64.b64decode(b64))
        webp = png_b64_to_webp(b64, max_dim=max_dim, lossless=True)
        dest.write_bytes(webp)
        return raw_len, len(webp)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for p_sz, w_sz in ex.map(_work, items):
            png_tot += p_sz
            webp_tot += w_sz
    return png_tot, webp_tot


def build_sprite_pack(pub_dir: Path, stem: str, groups: dict[str, tuple[str, list[str]]]) -> str:
    """Pack many tiny WebP sprites into ONE single binary file:
    [uint32_le hdrLen][UTF-8 JSON index {group: {key: [off, len]}}][raw concatenated WebP bytes].
    Eliminates 2,000+ HTTP round-trips so sprites render with zero network pop-in."""
    index: dict[str, dict[str, list[int]]] = {}
    blobs: list[bytes] = []
    offset = 0
    for grp, (subdir, keys) in groups.items():
        gmap: dict[str, list[int]] = {}
        base = pub_dir / subdir
        for k in keys:
            p = base / f'{k}.webp'
            if not p.exists():
                continue
            raw = p.read_bytes()
            gmap[k] = [offset, len(raw)]
            blobs.append(raw)
            offset += len(raw)
        index[grp] = gmap
    hdr = json.dumps(index, separators=(',', ':')).encode('utf-8')
    payload = struct.pack('<I', len(hdr)) + hdr + b''.join(blobs)
    rel = f'data/{stem}.{sha8(payload)}.bin'
    (pub_dir / rel).write_bytes(payload)
    return rel


def build_map_lqip_json(pub_dir: Path, map_keys: list[str], workers: int) -> str:
    """Generate tiny ~36px blurred WebP previews for all 3D maps in ONE ~60 KB JSON file
    so maps show instant terrain colors before full-res lossless WebP finishes loading."""
    from PIL import Image

    maps_dir = pub_dir / 'maps'

    def _make_one(k: str) -> tuple[str, str]:
        p = maps_dir / f'{k}.webp'
        if not p.exists():
            return k, ''
        im = Image.open(p)
        if im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGB')
        w, h = im.size
        nw = 36
        nh = max(12, min(72, int(round(h * (nw / max(1, w))))))
        im = im.resize((nw, nh), Image.Resampling.BILINEAR)
        buf = io.BytesIO()
        im.save(buf, format='WEBP', quality=42, method=4)
        return k, 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')

    out: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k, uri in ex.map(_make_one, map_keys):
            if uri:
                out[k] = uri
    txt = json.dumps(out, separators=(',', ':'))
    rel = f'data/map_lqip.{sha8(txt)}.json'
    (pub_dir / rel).write_text(txt, encoding='utf-8')
    return rel


def split_html_top_level(html: str) -> list[tuple[str, str]]:
    """Split an HTML fragment into its top-level element blocks [(tag_sig, full_html), ...]."""
    blocks: list[tuple[str, str]] = []
    depth = 0
    start = None
    cur_sig = ''
    for m in _HTML_ELEM_TAG_RE.finditer(html):
        is_close = m.group(1) == '/'
        tag = m.group(2).lower()
        attrs = m.group(3)
        self_close = attrs.rstrip().endswith('/') or tag in _HTML_VOID_TAGS
        if not is_close:
            if depth == 0:
                start = m.start()
                id_m = ID_ATTR_RE.search(attrs)
                cur_sig = f'{tag}#{id_m.group(1)}' if id_m else tag
            if not self_close:
                depth += 1
        else:
            depth = max(0, depth - 1)
            if depth == 0 and start is not None:
                blocks.append((cur_sig, html[start:m.end()]))
                start = None
    return blocks


def _iter_top_level_spans(html: str) -> list[tuple[int, int, str, str]]:
    """Return exact `(start, end, tag, attrs)` spans of every top-level HTML element."""
    spans: list[tuple[int, int, str, str]] = []
    depth = 0
    start: int | None = None
    cur_tag = ''
    cur_attrs = ''
    for m in _HTML_ELEM_TAG_RE.finditer(html):
        is_close = m.group(1) == '/'
        tag = m.group(2).lower()
        attrs = m.group(3)
        self_close = attrs.rstrip().endswith('/') or (tag in _HTML_VOID_TAGS)
        if not is_close:
            if depth == 0:
                if self_close:
                    spans.append((m.start(), m.end(), tag, attrs))
                    continue
                start = m.start()
                cur_tag = tag
                cur_attrs = attrs
            if not self_close:
                depth += 1
        else:
            depth = max(0, depth - 1)
            if depth == 0 and start is not None:
                spans.append((start, m.end(), cur_tag, cur_attrs))
                start = None
    return spans


def virtualize_atlas_stacks(sec_id: str, body_html: str, target_bytes: int = 48000) -> tuple[str, list[str], dict[str, str]]:
    """Virtualize ALL heavy Walkthrough containers & cards into lightweight
    `<div class="vblock" data-vb-sec="..." data-vb="N" style="min-height:...px"></div>` slots:
      1. Flex-column stacks: `.atlas-stack`, `.bt-stack`, `.ch-tail-beats`
      2. Multi-column grids: `.enc-grid`, `.bt-rod-grid` (emitted as even-count `.vblock.enc-grid` slices)
      3. Large multi-boss `.boss-spread` containers (>65 KB)
      4. Standalone heavy top-level cards (>=24 KB, e.g. `.boss-spread.milestone-page`, `.mb-card`)
    Returns `(shell_html, blocks_list, block_id_map)` where `block_id_map[anchorId] = f'{sec_id}:{idx}'`."""
    blocks: list[str] = []
    block_id_map: dict[str, str] = {}

    def _classify_vblock_cards(b_html: str) -> str:
        kinds: list[str] = []
        for _st, _en, _tag, attrs in _iter_top_level_spans(b_html):
            cm = _CLASS_ATTR_RE.search(attrs)
            toks = set((cm.group(1) if cm else '').split())
            if 'diff-challenge' in toks:
                continue
            if 'boss-spread' in toks and 'milestone-page' in toks:
                k = 'milestone'
            elif 'route-spread' in toks:
                k = 'bt-route' if 'bt-card' in toks else 'route'
            elif 'bt-rod-card' in toks:
                k = 'bt-rod'
            elif 'area-card' in toks:
                k = 'area'
            elif 'diff-pane' in toks:
                k = 'boss-team'
            elif 'ch-bento' in toks:
                k = 'bento'
            elif 'mb-card' in toks:
                k = 'mb-card'
            elif 'gift-page' in toks:
                k = 'gift'
            elif 'wt-secrets' in toks:
                k = 'secrets'
            elif 'ev-beat-card' in toks or 'ki-tip-card' in toks or 'sd-card' in toks:
                k = 'ev-beat'
            elif 'wt-stage' in toks:
                k = 'wt-stage'
            elif 'enc-grid' in toks:
                k = 'enc-grid'
            else:
                continue
            kinds.append(k)
        if not kinds:
            return ''
        runs: list[str] = []
        for k in kinds:
            if runs and runs[-1].split(':', 1)[0] == k:
                base, cnt = (runs[-1].split(':', 1) + ['1'])[:2]
                runs[-1] = f'{base}:{int(cnt) + 1}'
            else:
                runs.append(k)
        return ','.join(runs)

    def _register_block(b_html: str, extra_cls: str = '', min_h: int = 700, max_h: int = 4200, px_per_b: float = 1 / 36) -> str:
        b_idx = len(blocks)
        blocks.append(b_html)
        for aid in ID_ATTR_RE.findall(b_html):
            if aid not in block_id_map:
                block_id_map[aid] = f'{sec_id}:{b_idx}'
        est_h = max(min_h, min(max_h, int(len(b_html) * px_per_b)))
        cls_attr = f'vblock {extra_cls}'.strip()
        cards_sig = _classify_vblock_cards(b_html)
        cards_attr = f' data-vb-cards="{cards_sig}"' if cards_sig else ''
        return f'<div class="{cls_attr}" data-vb-sec="{sec_id}" data-vb="{b_idx}"{cards_attr} style="min-height:{est_h}px"></div>'

    def _chunk_stack_children(inner: str, tgt: int, extra_cls: str = '', prefer_even: bool = False) -> str:
        children = split_html_top_level(inner)
        if not children:
            return inner
        cur_parts: list[str] = []
        cur_len = 0
        slots: list[str] = []

        def _flush() -> None:
            nonlocal cur_parts, cur_len
            if not cur_parts:
                return
            slots.append(_register_block(''.join(cur_parts), extra_cls=extra_cls))
            cur_parts = []
            cur_len = 0

        for _sig, ch_html in children:
            if cur_parts and (cur_len + len(ch_html) > tgt):
                if not prefer_even or (len(cur_parts) % 2 == 0):
                    _flush()
            cur_parts.append(ch_html)
            cur_len += len(ch_html)
            if cur_len >= tgt and (not prefer_even or (len(cur_parts) % 2 == 0)):
                _flush()
        _flush()
        return ''.join(slots)

    # Pass 1: Virtualize vertical flex stacks (.atlas-stack, .bt-stack, .ch-tail-beats)
    p1_out: list[str] = []
    pos = 0
    while True:
        m = _STACK_OPEN_RE.search(body_html, pos)
        if not m:
            p1_out.append(body_html[pos:])
            break
        p1_out.append(body_html[pos:m.end()])
        scan = m.end()
        depth = 1
        end_inner = -1
        for dm in _DIV_TOKEN_RE.finditer(body_html, scan):
            if dm.group(0) == '</div>':
                depth -= 1
                if depth == 0:
                    end_inner = dm.start()
                    pos = dm.end()
                    break
            else:
                depth += 1
        if end_inner < 0:
            p1_out.append(body_html[m.end():])
            break
        inner = body_html[m.end():end_inner]
        children = split_html_top_level(inner)
        if len(children) <= 1 and len(inner) < 28000:
            p1_out.append(inner + '</div>')
        else:
            p1_out.append(_chunk_stack_children(inner, target_bytes) + '</div>')

    stage1 = ''.join(p1_out)

    # Pass 2: Virtualize heavy top-level elements (.enc-grid, .bt-rod-grid, multi-boss .boss-spread,
    # and any remaining standalone top-level block >= 24 KB that doesn't already hold .vblock slots)
    spans = _iter_top_level_spans(stage1)
    p2_out: list[str] = []
    cursor = 0
    for st, en, tag, attrs in spans:
        p2_out.append(stage1[cursor:st])
        elem_html = stage1[st:en]
        cursor = en
        cls_m = _CLASS_ATTR_RE.search(attrs)
        cls_tokens = set((cls_m.group(1) if cls_m else '').split())
        if 'data-vb-sec=' in elem_html:
            p2_out.append(elem_html)
            continue
        if tag == 'div' and ('enc-grid' in cls_tokens or 'bt-rod-grid' in cls_tokens) and len(elem_html) > 30000:
            grid_cls = 'enc-grid' if 'enc-grid' in cls_tokens else 'bt-rod-grid'
            open_end = elem_html.find('>') + 1
            inner = elem_html[open_end:-6]
            p2_out.append(_chunk_stack_children(inner, target_bytes, extra_cls=grid_cls, prefer_even=True))
        elif tag == 'div' and 'boss-spread' in cls_tokens and len(elem_html) > 65000:
            open_end = elem_html.find('>') + 1
            inner = elem_html[open_end:-6]
            p2_out.append(elem_html[:open_end] + _chunk_stack_children(inner, target_bytes, prefer_even=True) + '</div>')
        elif len(elem_html) >= 24000:
            p2_out.append(_register_block(elem_html, min_h=650, max_h=2800))
        else:
            p2_out.append(elem_html)
    p2_out.append(stage1[cursor:])

    return ''.join(p2_out), blocks, block_id_map


def extract_section_blocks(container_html: str) -> tuple[str, list[dict]]:
    """Split a container (#view-guide or #view-ref) into its eager prefix HTML
    and a list of lazy section descriptors `{id, className, style, headerHtml, bodyHtml}`."""
    sections: list[dict] = []
    # Find each <section ...> that contains <template class="sec-tpl"> or is a lazy ref appendix
    out_parts: list[str] = []
    i = 0
    n = len(container_html)

    while i < n:
        m = SEC_TPL_OPEN_RE.search(container_html, i)
        if not m:
            out_parts.append(container_html[i:])
            break
        tpl_start = m.start()
        # Locate enclosing <section ...> opening tag before tpl_start
        search_from = max(i, tpl_start - 20000)
        sec_opens = list(re.finditer(r'<section\b([^>]*)>', container_html[search_from:tpl_start]))
        if not sec_opens:
            raise RuntimeError(f'Found sec-tpl at offset {tpl_start} without enclosing <section>')
        sec_m = sec_opens[-1]
        sec_abs_start = search_from + sec_m.start()
        sec_abs_tag_end = search_from + sec_m.end()
        sec_attrs = sec_m.group(1)

        out_parts.append(container_html[i:sec_abs_start])

        # Walk balanced <template> tags to find matching </template>
        pos = m.end()
        depth = 1
        while depth > 0 and pos < n:
            nm = TPL_TOKEN_RE.search(container_html, pos)
            if not nm:
                raise RuntimeError('Unclosed <template class="sec-tpl">')
            if nm.group(0).startswith('</'):
                depth -= 1
                if depth == 0:
                    body_inner = container_html[m.end():nm.start()]
                    pos = nm.end()
                    break
            else:
                depth += 1
            pos = nm.end()

        # Find closing </section> immediately after </template>
        sec_close = container_html.find('</section>', pos)
        if sec_close < 0:
            raise RuntimeError('Missing </section> after sec-tpl')

        id_m = re.search(r'\bid="([^"]+)"', sec_attrs)
        cls_m = re.search(r'\bclass="([^"]+)"', sec_attrs)
        sty_m = re.search(r'\bstyle="([^"]+)"', sec_attrs)
        if not id_m:
            raise RuntimeError(f'Lazy <section> missing id attribute: {sec_attrs}')

        sections.append({
            'id': id_m.group(1),
            'className': cls_m.group(1) if cls_m else 'chapter lazy-sec',
            'style': sty_m.group(1) if sty_m else '',
            'headerHtml': container_html[sec_abs_tag_end:tpl_start].strip(),
            'bodyHtml': body_inner,
        })
        i = sec_close + len('</section>')

    return ''.join(out_parts), sections


def split_ref_sections(view_ref_html: str) -> tuple[str, list[dict]]:
    """Extract the #vol-ref header and ALL 9 appendix sections (converting static ones too)."""
    # Normalize any non-lazy appendices by wrapping their body in <template class="sec-tpl">
    html = view_ref_html
    for sid in ('app-econ', 'app-secrets', 'app-parity-ref'):
        pat = re.compile(
            rf'(<section\b[^>]*\bid="{re.escape(sid)}"[^>]*>)(\s*<div class="sec-eyebrow">.*?</div>\s*<h2[^>]*>.*?</h2>)(.*?)(</section>)',
            re.S,
        )
        m = pat.search(html)
        if not m:
            raise RuntimeError(f'Expected Reference section #{sid} not found')
        open_tag, hdr, body_inner, close_tag = m.group(1), m.group(2), m.group(3), m.group(4)
        if '<template class="sec-tpl">' in body_inner:
            continue
        if 'lazy-sec' not in open_tag:
            open_tag = re.sub(r'class="([^"]*)"', r'class="\1 lazy-sec"', open_tag, count=1)
        html = html[:m.start()] + f'{open_tag}{hdr}<template class="sec-tpl">{body_inner}</template>{close_tag}' + html[m.end():]

    return extract_section_blocks(html)



def _pack_files(raw: bytes, groups: dict[str, str] | None = None) -> dict[str, bytes]:
    header_len = struct.unpack_from('<I', raw)[0]
    index = json.loads(raw[4:4 + header_len])
    data = raw[4 + header_len:]
    files = {}
    for group, folder in (groups or {'': 'ani'}).items():
        entries = index.get(group, {}) if groups else index
        ext = 'webp' if groups else 'b2a'
        for key, span in entries.items():
            if not key or Path(key).name != key or '\\' in key:
                raise ValueError(f'Unsafe sprite name: {key!r}')
            start, size = map(int, span[:2])
            if min(start, size) < 0 or start + size > len(data):
                raise ValueError(f'Invalid sprite span: {key!r}')
            files[f'public/{folder}/{key}.{ext}'] = data[start:start + size]
    return files


def _animations(rom_ani_path: Path) -> dict[str, bytes]:
    raw = rom_ani_path.read_bytes() if rom_ani_path.is_file() else b''
    return _pack_files(raw) if len(raw) >= 8 else {}


def _write_snapshot_zip(web_dir: Path, snapshot_zip: Path) -> None:
    """Pack pre-built ROM-derived web assets (WebP maps, binary sprite packs, UI graphics,
    PWA icons, hashed data JSONs, virtualized chunks, and generated metadata and sprite manifest) into one compact
    deterministic archive (`data/guide/guide_assets.zip`) so CI & `make web-dev` run without the .nds ROM."""
    pub_dir = web_dir / 'public'
    gen_dir = web_dir / 'src' / 'generated'
    snapshot_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = snapshot_zip.with_suffix('.zip.tmp')

    # Already-compressed binary/image formats use ZIP_STORED; JSON/CSS use ZIP_DEFLATED level 9
    STORE_EXTS = {'.webp', '.png', '.bin', '.b2a'}
    # Exclude loose mon/shiny/tr/items WebPs (reconstructed in ~100ms from sprites-core.bin + sprites-shiny.bin)
    # and ani/*.b2a (stored separately in data/guide/rom_ani.bin)
    INCLUDE_PUB_DIRS = ('maps', 'ui', 'icons', 'data', 'chunks')

    with zipfile.ZipFile(tmp_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        def _add_file(fp: Path, arcname: str) -> None:
            comp = zipfile.ZIP_STORED if fp.suffix.lower() in STORE_EXTS else zipfile.ZIP_DEFLATED
            zi = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = comp
            zf.writestr(zi, fp.read_bytes())

        for sub in INCLUDE_PUB_DIRS:
            d = pub_dir / sub
            if not d.is_dir():
                continue
            for fp in sorted(d.rglob('*')):
                if fp.is_file():
                    _add_file(fp, f'public/{fp.relative_to(pub_dir).as_posix()}')

        for fp in sorted(gen_dir.rglob('*')):
            if fp.is_file():
                _add_file(fp, f'generated/{fp.relative_to(gen_dir).as_posix()}')

    tmp_zip.replace(snapshot_zip)


def export_from_builder(
    payload: dict,
    *,
    snapshot_zip: Path = DEFAULT_SNAPSHOT,
    rom_ani_path: Path = DEFAULT_ROM_ANI,
    web_dir: Path = DEFAULT_WEB,
    workers: int | None = None,
) -> dict:
    """Directly export ROM-extracted dicts & Walkthrough/Reference HTML from `build_full_guide.py`
    into `web/` AND write the compact committed ROM snapshot `data/guide/guide_assets.zip`."""
    t0 = time.monotonic()
    if workers is None:
        workers = min(8, os.cpu_count() or 4)

    pub_dir = web_dir / 'public'
    gen_dir = web_dir / 'src' / 'generated'

    # Preserve Unwritten-only maps (`bw1_*.webp`, `v3_*.webp`, `kanto_*.webp`, `sinnoh_*.webp`) across Vol. II guide rebuilds.
    preserved_unwritten_maps: dict[str, bytes] = {}
    maps_dir = pub_dir / 'maps'
    if maps_dir.is_dir():
        for fp in sorted(maps_dir.glob('*.webp')):
            if fp.name.startswith(('bw1_', 'v3_', 'kanto_', 'sinnoh_')):
                preserved_unwritten_maps[fp.name] = fp.read_bytes()
    if not preserved_unwritten_maps and snapshot_zip.is_file():
        with zipfile.ZipFile(snapshot_zip, 'r') as zf:
            for name in zf.namelist():
                if name.startswith(('public/maps/bw1_', 'public/maps/v3_', 'public/maps/kanto_', 'public/maps/sinnoh_')) and name.endswith('.webp'):
                    preserved_unwritten_maps[Path(name).name] = zf.read(name)

    for sub in ('maps', 'mon', 'shiny', 'tr', 'items', 'ui', 'chunks', 'data', 'icons'):
        p = pub_dir / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)
    for fname, blob in preserved_unwritten_maps.items():
        (pub_dir / 'maps' / fname).write_bytes(blob)
    if gen_dir.exists():
        shutil.rmtree(gen_dir)
    (gen_dir / 'ui').mkdir(parents=True, exist_ok=True)

    map_img_dict: dict[str, str] = payload['map_img_b64']
    mon_img_dict: dict[str, str] = payload['rom_mon_b64']
    shiny_img_dict: dict[str, str] = payload['rom_mon_shiny_b64']
    tr_spr_dict: dict[str, str] = payload['tr_spr_b64']
    item_icons_dict: dict[str, str] = payload['item_icons_b64']
    ui_css_raw_rules: list[str] = payload['ui_css_raw_rules']

    # 1. Convert all sprites & 3D maps to lossless WebP in parallel
    total_imgs = len(map_img_dict) + len(mon_img_dict) + len(shiny_img_dict) + len(tr_spr_dict) + len(item_icons_dict)
    print(f'[1/6] Converting {total_imgs:,} ROM images to lossless WebP ({workers} workers)...')
    batch: list[tuple[str, str, Path, int | None]] = []
    for k, uri in map_img_dict.items():
        batch.append((k, uri, pub_dir / 'maps' / f'{k}.webp', None))
    for k, uri in mon_img_dict.items():
        batch.append((k, uri, pub_dir / 'mon' / f'{k}.webp', None))
    for k, uri in shiny_img_dict.items():
        batch.append((k, uri, pub_dir / 'shiny' / f'{k}.webp', None))
    for k, uri in tr_spr_dict.items():
        batch.append((k, uri, pub_dir / 'tr' / f'{k}.webp', None))
    for k, uri in item_icons_dict.items():
        batch.append((k, uri, pub_dir / 'items' / f'{k}.webp', None))
    png_tot, webp_tot = write_webp_batch(batch, workers)
    print(f'      {png_tot/1024/1024:.2f} MB PNG -> {webp_tot/1024/1024:.2f} MB WebP ({webp_tot/max(1,png_tot)*100:.1f}%)')

    # 2. Generate PWA icons
    print('[2/6] Generating PWA icons (192, 512, maskable, Apple touch)...')
    generate_pwa_icons(pub_dir / 'icons')

    # 3. Convert UI graphics (badges, type/cat icons, Unova Town Map)
    print('[3/6] Generating UI graphics (badges, type/cat icons, Unova Town Map)...')
    ui_pub_cache: dict[str, str] = {}
    ui_gen_cache: dict[str, str] = {}

    def _save_ui_pub(b64: str, max_dim: int | None = None) -> str:
        ck = f'{sha10(b64.encode("ascii"))}_{max_dim or 0}'
        if ck not in ui_pub_cache:
            webp = png_b64_to_webp(b64, max_dim=max_dim, lossless=True)
            fn = f'{sha10(webp)}.webp'
            (pub_dir / 'ui' / fn).write_bytes(webp)
            ui_pub_cache[ck] = fn
        return ui_pub_cache[ck]

    def _save_ui_gen(b64: str, max_dim: int | None = None) -> str:
        ck = f'{sha10(b64.encode("ascii"))}_{max_dim or 0}'
        if ck not in ui_gen_cache:
            webp = png_b64_to_webp(b64, max_dim=max_dim, lossless=True)
            fn = f'{sha10(webp)}.webp'
            (gen_dir / 'ui' / fn).write_bytes(webp)
            ui_gen_cache[ck] = fn
        return ui_gen_cache[ck]

    ui_sprites = {}
    for rule in ui_css_raw_rules:
        selector = re.match(r'\.(gb-bg-[\w-]+)\s*\{', rule.strip())
        image = PNG_DATA_URI_RE.search(rule)
        if selector and image:
            name = selector.group(1)
            ui_sprites[name] = _save_ui_gen(image.group(1), max_dim=96)
    (gen_dir / 'ui-sprites.json').write_text(json.dumps(ui_sprites, indent=2) + '\n', encoding='utf-8')

    def _opt_html_imgs(h: str) -> str:
        def _rep(m: re.Match) -> str:
            if len(m.group(1)) < 600:
                return m.group(0)
            return f'ui/{_save_ui_pub(m.group(1))}'
        out = PNG_DATA_URI_RE.sub(_rep, h)
        out = MAPS_META_INLINE_RE.sub(r"(MAPS_META['\1']||{p:[]})", out)
        out = out.replace(' title="Click map to open zoomed full-screen viewer"', ' aria-label="Open zoomed full-screen map viewer"')
        out = replace_ui_emojis(out)
        return out

    # 4. Slice & virtualize Walkthrough & Reference HTML chunks
    print('[4/6] Virtualizing Walkthrough & Reference HTML chunks & anchor index...')
    topbar_html = _opt_html_imgs(payload['topbar_html'])
    _svg_auto = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg><span>Auto</span>'
    topbar_html = re.sub(
        r'(<button\b[^>]*\bid="theme-btn"[^>]*>).*?(</button>)',
        rf'\1{_svg_auto}\2',
        topbar_html,
        count=1,
        flags=re.S,
    )
    topbar_html = topbar_html.replace('<a class="j-step" ', '<a class="j-step current" ', 1)

    guide_intro_raw, guide_secs_raw = extract_section_blocks(payload['view_guide_inner'])
    ref_hdr_raw, ref_secs_raw = split_ref_sections(payload['view_ref_inner'])

    eager_intro_parts: list[str] = []
    pre_guide_secs: list[dict] = []
    for sig, blk_html in split_html_top_level(guide_intro_raw):
        if sig in ('section#controls-options', 'section#type-chart-sec', 'section#trainers-school', 'section#ch-1'):
            sec_id = sig.split('#', 1)[1]
            m_open = re.match(r'<section\b([^>]*)>(.*)</section>$', blk_html, re.S)
            if not m_open:
                eager_intro_parts.append(blk_html)
                continue
            attrs, inner_sec = m_open.group(1), m_open.group(2)
            cls_m = re.search(r'\bclass="([^"]+)"', attrs)
            sty_m = re.search(r'\bstyle="([^"]+)"', attrs)
            cls_val = (cls_m.group(1) if cls_m else 'chapter')
            if 'lazy-sec' not in cls_val:
                cls_val += ' lazy-sec'
            hdr_part = ''
            body_part = inner_sec
            if sec_id == 'ch-1':
                ch1_children = split_html_top_level(inner_sec)
                if ch1_children and 'ch-banner' in ch1_children[0][1][:80]:
                    hdr_part = ch1_children[0][1]
                    body_part = ''.join(h for _, h in ch1_children[1:])
            est_sec_h = 18000 if sec_id == 'ch-1' else (2200 if sec_id == 'trainers-school' else 900)
            sty_val = sty_m.group(1) if sty_m else f'--sec-h-d:{est_sec_h}px;--sec-h-m:{int(est_sec_h*1.4)}px'
            pre_guide_secs.append({
                'id': sec_id,
                'className': cls_val,
                'style': sty_val,
                'headerHtml': hdr_part,
                'bodyHtml': body_part,
            })
        elif sig == 'div#guide-end':
            continue
        else:
            eager_intro_parts.append(blk_html)

    guide_secs_raw = pre_guide_secs + guide_secs_raw

    id_to_sec: dict[str, str] = {}
    guide_sections_meta: list[dict] = []
    ref_sections_meta: list[dict] = []

    def _emit_chunk(stem: str, text: str, ext: str = 'json') -> str:
        rel = f'chunks/{stem}.{sha8(text)}.{ext}'
        (pub_dir / rel).write_text(text, encoding='utf-8')
        return rel

    eager_intro_html = _opt_html_imgs('\n'.join(eager_intro_parts).strip())

    total_vblocks = 0
    PACK_HEAD = 2
    PACK_SIZE = 4
    for sec in guide_secs_raw:
        body_opt = _opt_html_imgs(sec['bodyHtml'])
        hdr_opt = _opt_html_imgs(sec['headerHtml'])
        shell_html, vblocks, vb_id_map = virtualize_atlas_stacks(sec['id'], body_opt)
        total_vblocks += len(vblocks)
        for aid, loc in vb_id_map.items():
            if aid not in id_to_sec:
                id_to_sec[aid] = loc
        for aid in ID_ATTR_RE.findall(shell_html):
            if aid not in id_to_sec:
                id_to_sec[aid] = sec['id']
        packs_meta: list[dict] = []
        if len(vblocks) > PACK_HEAD + 2:
            head_blocks = vblocks[:PACK_HEAD]
            p_num = 1
            for start_i in range(PACK_HEAD, len(vblocks), PACK_SIZE):
                sub = vblocks[start_i:start_i + PACK_SIZE]
                pack_json = json.dumps(sub, separators=(',', ':'))
                pack_rel = _emit_chunk(f"{sec['id']}.p{p_num}", pack_json, 'json')
                packs_meta.append({'start': start_i, 'count': len(sub), 'url': pack_rel})
                p_num += 1
        else:
            head_blocks = vblocks
        chunk_payload = json.dumps({'shell': shell_html, 'blocks': head_blocks, 'packs': packs_meta}, separators=(',', ':'))
        chunk_rel = _emit_chunk(sec['id'], chunk_payload, 'json')
        guide_sections_meta.append({
            'id': sec['id'],
            'className': sec['className'],
            'style': sec['style'],
            'headerHtml': hdr_opt,
            'chunkUrl': chunk_rel,
            'vblockCount': len(vblocks),
        })

    for sec in ref_secs_raw:
        body_opt = _opt_html_imgs(sec['bodyHtml'])
        hdr_opt = _opt_html_imgs(sec['headerHtml'])
        for aid in ID_ATTR_RE.findall(body_opt):
            if aid not in id_to_sec:
                id_to_sec[aid] = sec['id']
        chunk_payload = json.dumps({'shell': body_opt, 'blocks': []}, separators=(',', ':'))
        chunk_rel = _emit_chunk(sec['id'], chunk_payload, 'json')
        ref_sections_meta.append({
            'id': sec['id'],
            'className': sec['className'],
            'style': sec['style'],
            'headerHtml': hdr_opt,
            'chunkUrl': chunk_rel,
            'vblockCount': 0,
        })

    print(f'      Exported {len(guide_sections_meta)} guide chunks ({total_vblocks} virtualized atlas blocks) + {len(ref_sections_meta)} ref chunks ({len(id_to_sec):,} deep-link IDs)')

    # 5. Write external hashed JSON data bundles & binary sprite packs
    print('[5/6] Writing binary sprite packs & hashed JSON data bundles...')
    core_json = json.dumps(payload['core_payload'], separators=(',', ':'))
    dex_list = payload['dex_list']
    dex_raw = json.dumps(dex_list, separators=(',', ':'))
    dex_idx_list = [
        {
            'i': p['i'],
            'd': p['d'],
            'n': p['n'],
            's': p['s'],
            't': p['t'],
            'ct': p.get('ct', ''),
            'ab': p.get('ab', []),
            'st': p['st'],
            'ob': p['ob'],
            'ds': p.get('ds', ''),
            'r': p.get('r', 0),
            'c': p.get('c', 0),
            'm': p.get('m', 0),
            'nt': p.get('nt', 0),
            'lg': p.get('lg', 0),
            'ms': p.get('ms', ''),
            'hw': 1 if p.get('lc') else 0,
            'ml': len(p.get('ls') or ()),
        }
        for p in dex_list
    ]
    dex_idx_json = json.dumps(dex_idx_list, separators=(',', ':'))
    tr_mons_raw = json.dumps(payload['tr_mons'], separators=(',', ':'))
    pf_data_raw = json.dumps(payload['pf_data'], separators=(',', ':'))
    id_map_json = json.dumps(id_to_sec, separators=(',', ':'))

    def _emit_data(stem: str, text: str) -> str:
        rel = f'data/{stem}.{sha8(text)}.json'
        (pub_dir / rel).write_text(text, encoding='utf-8')
        return rel

    sprites_core_rel = build_sprite_pack(pub_dir, 'sprites-core', {
        'm': ('mon', list(mon_img_dict.keys())),
        't': ('tr', list(tr_spr_dict.keys())),
        'i': ('items', list(item_icons_dict.keys())),
    })
    sprites_shiny_rel = build_sprite_pack(pub_dir, 'sprites-shiny', {
        's': ('shiny', list(shiny_img_dict.keys())),
    })
    map_lqip_rel = build_map_lqip_json(pub_dir, list(map_img_dict.keys()), workers)

    data_urls = {
        'core': _emit_data('core', core_json),
        'dexIdx': _emit_data('dex_idx', dex_idx_json),
        'dex': _emit_data('dex', dex_raw),
        'trMons': _emit_data('tr_mons', tr_mons_raw),
        'pf': _emit_data('pf', pf_data_raw),
        'idMap': _emit_data('id_map', id_map_json),
        'spritesCore': sprites_core_rel,
        'spritesShiny': sprites_shiny_rel,
        'mapLqip': map_lqip_rel,
    }

    animations = _animations(rom_ani_path)
    ani_dir = pub_dir / 'ani'
    if ani_dir.exists():
        shutil.rmtree(ani_dir)
    ani_dir.mkdir()
    for name, content in animations.items():
        (web_dir / name).write_bytes(content)
    ani_keys = sorted(Path(name).stem for name in animations)

    # 6. Write compact Svelte metadata bundle & pack committed snapshot archive
    print('[6/6] Writing web/src/generated/meta.json & packing compact ROM snapshot...')
    retyped_cnt = sum(1 for p in dex_list if p.get('r'))
    changed_cnt = sum(1 for p in dex_list if p.get('c'))
    meta = {
        'types': payload['types'],
        'tcol': payload['tcol'],
        'typeEff': payload['type_eff'],
        'gymBadges': payload['gym_badges'],
        'trkTotalsInit': payload['trk_totals_init'],
        'trTidToKey': payload['tr_tid_to_key'],
        'mapKeys': sorted(set(map_img_dict.keys()) | {Path(fn).stem for fn in preserved_unwritten_maps if fn.startswith(('v3_', 'kanto_', 'sinnoh_'))}),
        'shinyKeys': list(shiny_img_dict.keys()),
        'monKeys': list(mon_img_dict.keys()),
        'aniKeys': ani_keys,
        'trSprKeys': list(tr_spr_dict.keys()),
        'itemKeys': list(item_icons_dict.keys()),
        'data': data_urls,
        'introHtml': eager_intro_html,
        'guideSections': guide_sections_meta,
        'refHeaderHtml': _opt_html_imgs(ref_hdr_raw.strip()),
        'refSections': ref_sections_meta,
        'refSecIds': [s['id'] for s in ref_sections_meta],
        'topbarHtml': topbar_html,
        'dexCounts': {
            'total': len(dex_list),
            'retyped': retyped_cnt,
            'changed': changed_cnt,
        },
    }
    (gen_dir / 'meta.json').write_text(json.dumps(meta, separators=(',', ':')), encoding='utf-8')
    _write_snapshot_zip(web_dir, snapshot_zip)
    snap_mb = snapshot_zip.stat().st_size / 1024 / 1024
    print(f'Done in {time.monotonic() - t0:.1f}s -> {web_dir} & {snapshot_zip} ({snap_mb:.2f} MB)')
    return meta


def _guide_path(web: Path, name: str) -> Path:
    parts = Path(name).parts
    public = {'maps', 'mon', 'shiny', 'tr', 'items', 'ui', 'chunks', 'data', 'icons', 'ani'}
    if (len(parts) < 3 or '..' in parts or '\\' in name or
            not (parts[:2] == ('src', 'generated') or (parts[0] == 'public' and parts[1] in public))):
        raise ValueError(f'Unsafe guide path: {name!r}')
    path = web / name
    if path.resolve() != path:
        raise ValueError(f'Symlink in guide path: {name!r}')
    return path


def _digest(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _replace(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    os.chmod(tmp.name, 0o644)
    os.replace(tmp.name, path)


def unpack_snapshot(
    snapshot_zip: Path = DEFAULT_SNAPSHOT,
    web_dir: Path = DEFAULT_WEB,
    rom_ani_path: Path = DEFAULT_ROM_ANI,
) -> None:
    """Verify the previous extraction or reconcile the complete snapshot in memory."""
    t0 = time.monotonic()
    web_dir = web_dir.resolve()
    state = web_dir / '.guide-state.json'
    inputs = [_digest(snapshot_zip), _digest(rom_ani_path), _digest(Path(__file__))]
    if inputs[0] is None:
        raise FileNotFoundError(f'ROM asset snapshot not found: {snapshot_zip}. Run make guide.')
    try:
        previous = json.loads(state.read_bytes())
        old = previous['outputs']
        if not isinstance(old, dict) or 'src/generated/meta.json' not in old:
            raise ValueError('Invalid snapshot state')
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        previous, old = {}, {}

    if previous.get('inputs') == inputs and all(
        _digest(_guide_path(web_dir, name)) == digest for name, digest in old.items()
    ):
        print(f'Verified {len(old)} guide files in {time.monotonic() - t0:.2f}s')
        return

    files = {}
    with zipfile.ZipFile(snapshot_zip) as archive:
        for entry in archive.infolist():
            name = entry.filename
            if entry.is_dir() or not name.startswith(('public/', 'generated/')):
                continue
            if name.startswith('generated/'):
                name = 'src/' + name
            _guide_path(web_dir, name)
            files[name] = archive.read(entry)

    legacy = files.pop('src/generated/ui-css.css', None)
    if legacy is not None:
        sprites = dict(re.findall(
            r'\.(gb-bg-[\w-]+)\s*\{\s*background-image:\s*url\("\./ui/([\w.-]+)"\)',
            legacy.decode(),
        ))
        if not sprites:
            raise ValueError('Could not read the legacy guide sprite manifest')
        files['src/generated/ui-sprites.json'] = (json.dumps(sprites, indent=2) + '\n').encode()

    meta_name = 'src/generated/meta.json'
    meta = json.loads(files[meta_name])
    for key, groups in [('spritesCore', {'m': 'mon', 't': 'tr', 'i': 'items'}), ('spritesShiny', {'s': 'shiny'})]:
        files.update(_pack_files(files['public/' + meta['data'][key]], groups))
    animations = _animations(rom_ani_path)
    files.update(animations)
    ani_keys = sorted(Path(name).stem for name in animations)
    if meta.get('aniKeys') != ani_keys:
        meta['aniKeys'] = ani_keys
        files[meta_name] = json.dumps(meta, separators=(',', ':')).encode()

    outputs = {}
    for name, content in files.items():
        target = _guide_path(web_dir, name)
        outputs[name] = hashlib.sha256(content).hexdigest()
        if _digest(target) != outputs[name]:
            if target.exists():
                _replace(target, content)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
    for name in old.keys() - files.keys():
        target = _guide_path(web_dir, name)
        if target.is_file() and _digest(target) == old[name]:
            target.unlink()
    current = {'inputs': inputs, 'outputs': outputs}
    if previous != current:
        _replace(state, json.dumps(current, sort_keys=True).encode())

    print(
        f'Unpacked {snapshot_zip.name} ({snapshot_zip.stat().st_size/1024/1024:.2f} MB) + '
        f'{len(ani_keys)} ROM animations -> {web_dir} in {time.monotonic() - t0:.2f}s'
    )


def sync_pokedex_entries_in_snapshot(
    snapshot_zip: Path = DEFAULT_SNAPSHOT,
    web_dir: Path = DEFAULT_WEB,
    rom_ani_path: Path = DEFAULT_ROM_ANI,
) -> None:
    """Sync curated Pokédex entries (base species, regional/alt forms & all 130 Megas) from
    `data/unwritten/base/pokedex_entries.json` into `data/guide/guide_assets.zip` and `web/`."""
    dex_json_path = REPO / 'data' / 'unwritten' / 'base' / 'pokedex_entries.json'
    cur_data = json.loads(dex_json_path.read_text(encoding='utf-8'))
    cur_sp = cur_data.get('species', {})
    cur_forms = cur_data.get('forms', {})
    cur_megas = cur_data.get('megas', {})

    unpack_snapshot(snapshot_zip, web_dir, rom_ani_path)
    pub_dir = web_dir / 'public'
    gen_dir = web_dir / 'src' / 'generated'
    meta_path = gen_dir / 'meta.json'
    meta = json.loads(meta_path.read_text(encoding='utf-8'))

    old_dex_rel = meta['data']['dex']
    old_idx_rel = meta['data']['dexIdx']
    dex_list = json.loads((pub_dir / old_dex_rel).read_text(encoding='utf-8'))

    updated_megas = 0
    updated_forms = 0
    updated_base = 0
    for p in dex_list:
        nat = int(p['d'])
        fm = int(p.get('f', 0))
        rec = None
        if fm > 0:
            rec = cur_megas.get(f'{nat}:{fm}')
            if rec:
                updated_megas += 1
            else:
                rec = cur_forms.get(f'{nat}:{fm}')
                if rec:
                    updated_forms += 1
        else:
            rec = cur_sp.get(str(nat))
            if rec:
                updated_base += 1
        if rec and rec.get('text_full'):
            p['ds'] = ' '.join(rec['text_full'].replace('\n', ' ').split())
            p['dg'] = rec.get('source_game', '')

    dex_raw = json.dumps(dex_list, separators=(',', ':'))
    dex_idx_list = [
        {
            'i': p['i'],
            'd': p['d'],
            'n': p['n'],
            's': p['s'],
            't': p['t'],
            'ct': p.get('ct', ''),
            'ab': p.get('ab', []),
            'st': p['st'],
            'ob': p['ob'],
            'ds': p.get('ds', ''),
            'r': p.get('r', 0),
            'c': p.get('c', 0),
            'm': p.get('m', 0),
            'nt': p.get('nt', 0),
            'lg': p.get('lg', 0),
            'ms': p.get('ms', ''),
            'hw': 1 if p.get('lc') else 0,
            'ml': len(p.get('ls') or ()),
        }
        for p in dex_list
    ]
    dex_idx_json = json.dumps(dex_idx_list, separators=(',', ':'))

    # Remove old hashed dex/dex_idx files and emit fresh content-hashed bundles
    for old_rel in (old_dex_rel, old_idx_rel):
        old_p = pub_dir / old_rel
        if old_p.exists():
            old_p.unlink()

    new_dex_rel = f'data/dex.{sha8(dex_raw)}.json'
    new_idx_rel = f'data/dex_idx.{sha8(dex_idx_json)}.json'
    (pub_dir / new_dex_rel).write_text(dex_raw, encoding='utf-8')
    (pub_dir / new_idx_rel).write_text(dex_idx_json, encoding='utf-8')
    meta['data']['dex'] = new_dex_rel
    meta['data']['dexIdx'] = new_idx_rel
    meta_path.write_text(json.dumps(meta, separators=(',', ':')), encoding='utf-8')

    _write_snapshot_zip(web_dir, snapshot_zip)
    print(
        f'Synced Pokédex entries -> {snapshot_zip} '
        f'({updated_base} base, {updated_forms} regional/alt forms, {updated_megas} Megas; '
        f'dex={new_dex_rel}, dexIdx={new_idx_rel})'
    )


def main() -> None:
    ap = argparse.ArgumentParser(description='Unpack committed ROM asset snapshot into the Svelte web app.')
    ap.add_argument('--unpack', action='store_true', default=True, help='Unpack data/guide/guide_assets.zip into web/ (default)')
    ap.add_argument('--sync-pokedex', action='store_true', default=False, help='Sync data/unwritten/base/pokedex_entries.json into guide_assets.zip & web/')
    ap.add_argument('--snapshot', type=Path, default=DEFAULT_SNAPSHOT)
    ap.add_argument('--rom-ani', type=Path, default=DEFAULT_ROM_ANI)
    ap.add_argument('--web', type=Path, default=DEFAULT_WEB)
    args = ap.parse_args()
    if args.sync_pokedex:
        sync_pokedex_entries_in_snapshot(args.snapshot, args.web, args.rom_ani)
    else:
        unpack_snapshot(args.snapshot, args.web, args.rom_ani)


if __name__ == '__main__':
    main()
