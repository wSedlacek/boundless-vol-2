#!/usr/bin/env python3
"""Export ROM-derived data, WebP assets, HTML chunks, PWA icons, and generated metadata
from docs/redux/redux_full_guide.html into the Svelte 5 + Vite web app (`web/`).

Runs in ~4 seconds with ZERO proprietary .nds ROM dependencies (usable directly in GitHub Actions).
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
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent.parent
DEFAULT_SRC = REPO / 'docs' / 'redux' / 'redux_full_guide.html'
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
_HTML_TAG_SPLIT_RE = re.compile(r'(<[^>]+>)')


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
    raw = base64.b64decode(b64_str)
    im = Image.open(io.BytesIO(raw))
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
    icons_dir.mkdir(parents=True, exist_ok=True)

    def _render(size: int, maskable: bool = False, solid_bg: bool = True) -> Image.Image:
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


def extract_json_const(js: str, name: str) -> str:
    m = re.search(rf'^const\s+{re.escape(name)}\s*=\s*(.*?);\s*$', js, flags=re.M)
    if not m:
        raise RuntimeError(f'Could not locate `const {name} = ...;` in guide JS')
    return m.group(1)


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
    tag_re = re.compile(r'<(/?)([a-zA-Z0-9-]+)([^>]*)>')
    voids = {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'col', 'area', 'base', 'embed', 'param', 'track', 'wbr'}
    blocks: list[tuple[str, str]] = []
    depth = 0
    start = None
    cur_sig = ''
    for m in tag_re.finditer(html):
        is_close = m.group(1) == '/'
        tag = m.group(2).lower()
        attrs = m.group(3)
        self_close = attrs.rstrip().endswith('/') or tag in voids
        if not is_close:
            if depth == 0:
                start = m.start()
                id_m = re.search(r'\bid="([^"]+)"', attrs)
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
    tag_re = re.compile(r'<(/?)([a-zA-Z0-9-]+)([^>]*)>')
    voids = {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'col', 'area', 'base', 'embed', 'param', 'track', 'wbr'}
    spans: list[tuple[int, int, str, str]] = []
    depth = 0
    start: int | None = None
    cur_tag = ''
    cur_attrs = ''
    for m in tag_re.finditer(html):
        is_close = m.group(1) == '/'
        tag = m.group(2).lower()
        attrs = m.group(3)
        self_close = attrs.rstrip().endswith('/') or (tag in voids)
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
    div_re = re.compile(r'<div\b|</div>')

    def _register_block(b_html: str, extra_cls: str = '', min_h: int = 700, max_h: int = 4200, px_per_b: float = 1 / 36) -> str:
        b_idx = len(blocks)
        blocks.append(b_html)
        for aid in ID_ATTR_RE.findall(b_html):
            if aid not in block_id_map:
                block_id_map[aid] = f'{sec_id}:{b_idx}'
        est_h = max(min_h, min(max_h, int(len(b_html) * px_per_b)))
        cls_attr = f'vblock {extra_cls}'.strip()
        return f'<div class="{cls_attr}" data-vb-sec="{sec_id}" data-vb="{b_idx}" style="min-height:{est_h}px"></div>'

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
    stack_open_re = re.compile(r'<div class="(atlas-stack|bt-stack|ch-tail-beats)">')
    p1_out: list[str] = []
    pos = 0
    while True:
        m = stack_open_re.search(body_html, pos)
        if not m:
            p1_out.append(body_html[pos:])
            break
        p1_out.append(body_html[pos:m.end()])
        scan = m.end()
        depth = 1
        end_inner = -1
        for dm in div_re.finditer(body_html, scan):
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
        cls_m = re.search(r'\bclass="([^"]*)"', attrs)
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
    """Extract the #vol-ref header and ALL 9 appendix sections (converting the 3 static ones too)."""
    # First normalize the 3 non-lazy appendices by wrapping their body in <template class="sec-tpl">
    html = view_ref_html
    for sid in ('app-econ', 'app-secrets', 'app-parity-ref'):
        pat = re.compile(
            rf'(<section\b[^>]*\bid="{re.escape(sid)}"[^>]*>)(\s*<div class="sec-eyebrow">.*?</div>\s*<h2[^>]*>.*?</h2>)(.*?)(</section>)',
            re.S,
        )
        m = pat.search(html)
        if not m:
            raise RuntimeError(f'Expected static Reference section #{sid} not found')
        open_tag, hdr, body_inner, close_tag = m.group(1), m.group(2), m.group(3), m.group(4)
        if 'lazy-sec' not in open_tag:
            open_tag = re.sub(r'class="([^"]*)"', r'class="\1 lazy-sec"', open_tag, count=1)
        html = html[:m.start()] + f'{open_tag}{hdr}<template class="sec-tpl">{body_inner}</template>{close_tag}' + html[m.end():]

    return extract_section_blocks(html)


def write_modular_styles(css_raw: str, styles_dir: Path) -> list[str]:
    """Split the monolithic stylesheet into 9 clean, human-editable CSS modules in web/src/styles/
    (stripping the 37 base64 image rules which are emitted separately to web/src/generated/ui-css.css)."""
    styles_dir.mkdir(parents=True, exist_ok=True)
    # Remove the 37 single-line data:image/png background-image rules (emitted to generated/ui-css.css)
    css_lines = []
    for line in css_raw.splitlines():
        if 'data:image/png;base64,' in line and (
            line.strip().startswith('.t-bg-')
            or line.strip().startswith('.cat-bg-')
            or line.strip().startswith('.gb-bg-')
        ):
            continue
        css_lines.append(line)

    # Locate clean section landmarks dynamically so line shifts never break splitting
    def _find_line(needle: str, start: int = 0) -> int:
        for idx in range(start, len(css_lines)):
            if needle in css_lines[idx]:
                return idx
        raise RuntimeError(f'CSS section landmark not found: {needle!r}')

    i_cover = _find_line("/* Collector's Cover */")
    i_modals = _find_line('/* Global Clickable Guide Links & Unified Interactive Encyclopedia Modal */', i_cover)
    i_atlas = _find_line('/* Full In-Game 3D Route & Dungeon Atlas */', i_modals)
    i_school = _find_line("/* Complete Trainer's School & Pokémon Fundamentals Manual */", i_atlas)
    i_dark = _find_line('Dark Mode Theme', i_school) - 1
    i_tracker = _find_line('Badge Obtained', i_dark) - 1
    # Find the major comment banner before Mobile Phones
    i_mobile = _find_line('/* Mobile Phones (<= 720px)', i_tracker)
    # Back up to the === banner right before mobile if present
    for back in range(i_mobile - 1, max(i_tracker, i_mobile - 60), -1):
        if '/* ===' in css_lines[back] and back + 1 < len(css_lines) and ('Responsive' in css_lines[back + 1] or 'Mobile' in css_lines[back + 1]):
            i_mobile = back
            break
    i_profile = _find_line('Floating LiveSync Status Pill', i_mobile)
    for back in range(i_profile - 1, max(i_mobile, i_profile - 30), -1):
        if '/* ===' in css_lines[back]:
            i_profile = back
            break

    slices = [
        ('01-base-topbar.css', css_lines[0:i_cover]),
        ('02-walkthrough-dex.css', css_lines[i_cover:i_modals]),
        ('03-modals.css', css_lines[i_modals:i_atlas]),
        ('04-atlas.css', css_lines[i_atlas:i_school]),
        ('05-school.css', css_lines[i_school:i_dark]),
        ('06-dark.css', css_lines[i_dark:i_tracker]),
        ('07-tracker-badges.css', css_lines[i_tracker:i_mobile]),
        ('08-mobile.css', css_lines[i_mobile:i_profile]),
        ('09-profile.css', css_lines[i_profile:]),
    ]

    # Verify balanced braces across every emitted module
    written = []
    for fname, lines in slices:
        content = '\n'.join(lines).strip() + '\n'
        no_cmt = re.sub(r'/\*.*?\*/', '', content, flags=re.S)
        if no_cmt.count('{') != no_cmt.count('}'):
            raise RuntimeError(f'Unbalanced braces in split CSS module {fname}: {no_cmt.count("{")} vs {no_cmt.count("}")}')
        (styles_dir / fname).write_text(content, encoding='utf-8')
        written.append(fname)
    return written


def build_profile_engine_module(profile_js_raw: str) -> str:
    """Wrap the extracted Profile / Save Parser / LiveSync / Damage Calc / Unova Connect JS
    as a clean ES module that dynamically imports `jsqr` from npm only when QR scanning is used."""
    jsqr_start = profile_js_raw.find('/*!\n * Minified by jsDelivr')
    if jsqr_start < 0:
        jsqr_start = profile_js_raw.find('/*\n * Minified by jsDelivr')
    if jsqr_start < 0:
        jsqr_start = profile_js_raw.find('!function(o,e){"object"==typeof exports')
    if jsqr_start < 0:
        raise RuntimeError('Could not locate embedded jsqr inside profile JS')
    jsqr_line_end = profile_js_raw.find('\n', profile_js_raw.find('!function(o,e){', jsqr_start))
    pjs = profile_js_raw[:jsqr_start] + profile_js_raw[jsqr_line_end + 1:]

    # Inject dynamic npm `import('jsqr')` right before QR decode & camera start
    old_dec = '  async function lsDecodeQrBitmap(src, srcW, srcH) {'
    if old_dec not in pjs:
        raise RuntimeError('Expected lsDecodeQrBitmap in profile JS')
    pjs = pjs.replace(
        old_dec,
        old_dec + '\n    await __loadJsQr();',
        1,
    )
    old_cam = '  async function lsQrStartCamera() {'
    if old_cam not in pjs:
        raise RuntimeError('Expected lsQrStartCamera in profile JS')
    pjs = pjs.replace(
        old_cam,
        old_cam + '\n    __loadJsQr().catch(() => {});',
        1,
    )

    old_init = """  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initProfileSuite);
  else initProfileSuite();"""
    if old_init not in pjs:
        raise RuntimeError('Expected profile auto-init lines not found')
    pjs = pjs.replace(old_init, '  initProfileSuite();', 1)

    return (
        '// Auto-generated from docs/redux/redux_full_guide.html by tools/guide/export_web_data.py\n'
        '// Loaded lazily via dynamic import() when the Trainer Profile / LiveSync view is used.\n'
        'let _jsQrPromise = null;\n'
        'function __loadJsQr() {\n'
        '  if (typeof window.jsQR === "function") return Promise.resolve();\n'
        '  if (!_jsQrPromise) {\n'
        '    _jsQrPromise = import("jsqr").then((m) => {\n'
        '      window.jsQR = m.default || m;\n'
        '    });\n'
        '  }\n'
        '  return _jsQrPromise;\n'
        '}\n\n'
        'let _initialized = false;\n'
        'export function initProfileEngine(deps) {\n'
        '  if (_initialized) return;\n'
        '  _initialized = true;\n'
        '  const {\n'
        '    PF_DATA, DEX, DEX_BY_I, DEX_BY_NAME, DEX_BY_DEXNUM,\n'
        '    MON_IMG, MOVES, ITEMS_DB, ABILITIES_DB,\n'
        '    TYPES, TCOL, TFG, TYPE_EFF, TYPE_IMG, CAT_IMG, CAT_LBL,\n'
        '    TRK, saveTrk, updateTrackerBtn, syncTrkKey, syncBadgeBars,\n'
        '    esc, tpill, catImg, getTrainers, getTrainerMons, getShinyImg,\n'
        '    openDexModal, openTrainerModal, openItemModal,\n'
        '    setGuideView, scrollToAnchor, showGuideToast,\n'
        '    setDifficulty, setStarter, trkKeyForTid,\n'
        '  } = deps;\n'
        + pjs
        + '\n}\n'
    )


def export_web_data(src_html: Path, web_dir: Path, workers: int, write_styles: bool = False) -> None:
    t0 = time.monotonic()
    if not src_html.is_file():
        raise FileNotFoundError(f'Source strategy guide not found: {src_html}')

    raw = src_html.read_text(encoding='utf-8')
    pub_dir = web_dir / 'public'
    gen_dir = web_dir / 'src' / 'generated'
    styles_dir = web_dir / 'src' / 'styles'

    # Clean generated asset directories (preserve manifest.webmanifest & sw.js in public/)
    for sub in ('maps', 'mon', 'shiny', 'tr', 'items', 'ui', 'chunks', 'data', 'icons'):
        p = pub_dir / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)
    if gen_dir.exists():
        shutil.rmtree(gen_dir)
    (gen_dir / 'ui').mkdir(parents=True, exist_ok=True)

    # 1. Extract major regions
    head_end = raw.find('</head>')
    head_html = raw[:head_end]
    head_styles = list(re.finditer(r'<style[^>]*>(.*?)</style>', head_html, flags=re.S))
    css_raw = head_styles[1].group(1)

    json_tag_start = raw.find('<script type="application/json" id="data-map-img">')
    body_html = raw[head_end + len('</head>'):json_tag_start]
    tail_html = raw[json_tag_start:]

    def _extract_json_tag(tag_id: str) -> str:
        m = re.search(rf'<script type="application/json" id="{re.escape(tag_id)}">(.*?)</script>', tail_html, flags=re.S)
        if not m:
            raise RuntimeError(f'Missing JSON script tag #{tag_id}')
        return m.group(1)

    map_img_dict: dict[str, str] = json.loads(_extract_json_tag('data-map-img'))
    shiny_img_dict: dict[str, str] = json.loads(_extract_json_tag('data-shiny-img'))
    tr_mons_raw = _extract_json_tag('data-tr-mons')
    trainers_raw = _extract_json_tag('data-trainers')

    after_trainers = tail_html.find('</script>', tail_html.find('id="data-trainers"')) + len('</script>')
    full_js = re.search(r'<script>(.*?)</script>', tail_html[after_trainers:], flags=re.S).group(1)

    pf_pos = full_js.find('\nconst PF_DATA = ')
    main_js_raw = full_js[:pf_pos]
    pf_section = full_js[pf_pos + 1:]
    pf_line_end = pf_section.find(';\n')
    pf_data_raw = pf_section[len('const PF_DATA = '):pf_line_end]
    profile_js_raw = pf_section[pf_line_end + 2:]

    mon_img_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'MON_IMG'))
    tr_spr_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'TR_SPR_IMG'))
    item_icons_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'ITEM_ICONS'))
    type_img_list: list[str] = json.loads(extract_json_const(main_js_raw, 'TYPE_IMG'))
    cat_img_list: list[str] = json.loads(extract_json_const(main_js_raw, 'CAT_IMG'))

    # 2. Convert all sprites & maps to lossless WebP in parallel
    print(f'[1/6] Converting {len(map_img_dict)+len(mon_img_dict)+len(shiny_img_dict)+len(tr_spr_dict)+len(item_icons_dict):,} images to lossless WebP ({workers} workers)...')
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

    # Generate PWA icons
    print('[2/6] Generating PWA icons (192, 512, maskable, Apple touch)...')
    generate_pwa_icons(pub_dir / 'icons')

    # 3. Extract CSS UI icons & badges (for Vite-resolved ui-css.css) and HTML inline PNGs (public/ui/)
    print('[3/6] Extracting UI graphics (badges, type/cat icons, Unova Town Map)...')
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

    ui_css_rules = []
    for line in css_raw.splitlines():
        st = line.strip()
        if 'data:image/png;base64,' in st and (st.startswith('.t-bg-') or st.startswith('.cat-bg-') or st.startswith('.gb-bg-')):
            max_d = 96 if st.startswith('.gb-bg-') else None
            new_line = PNG_DATA_URI_RE.sub(lambda m: f'./ui/{_save_ui_gen(m.group(1), max_dim=max_d)}', st)
            ui_css_rules.append(new_line)
    (gen_dir / 'ui-css.css').write_text('\n'.join(ui_css_rules) + '\n', encoding='utf-8')

    if write_styles:
        written_css = write_modular_styles(css_raw, styles_dir)
        print(f'      Wrote {len(written_css)} modular CSS files to {styles_dir}')

    def _inline_ui_webp(b64: str) -> str:
        w = png_b64_to_webp(b64, lossless=True)
        return 'data:image/webp;base64,' + base64.b64encode(w).decode('ascii')

    type_urls = [_inline_ui_webp(u.split(',', 1)[1]) for u in type_img_list]
    cat_urls = [_inline_ui_webp(u.split(',', 1)[1]) for u in cat_img_list]

    def _opt_html_imgs(h: str) -> str:
        def _rep(m: re.Match) -> str:
            if len(m.group(1)) < 600:
                return m.group(0)
            return f'ui/{_save_ui_pub(m.group(1))}'
        out = PNG_DATA_URI_RE.sub(_rep, h)
        out = MAPS_META_INLINE_RE.sub(r"(MAPS_META['\1']||{p:[]})", out)
        # Prevent native browser tooltip on .atlas-viewport from overlapping custom map pin tooltips
        out = out.replace(' title="Click map to open zoomed full-screen viewer"', ' aria-label="Open zoomed full-screen map viewer"')
        out = replace_ui_emojis(out)
        return out

    # 4. Slice Walkthrough, Reference, Topbar, LiveBar, and Profile HTML cleanly
    print('[4/6] Exporting lazy Walkthrough/Reference/Profile chunks & anchor index...')
    tb_start = body_html.find('<nav class="topbar"')
    tb_end = body_html.find('</nav>', tb_start) + len('</nav>')
    topbar_html = _opt_html_imgs(body_html[tb_start:tb_end])
    # Match hydrated default state in SSR topbar so zero horizontal/visual shift occurs when JS mounts!
    _svg_auto = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg> Auto'
    topbar_html = re.sub(
        r'(<button\b[^>]*\bid="theme-btn"[^>]*>).*?(</button>)',
        rf'\1{_svg_auto}\2',
        topbar_html,
        count=1,
        flags=re.S,
    )
    topbar_html = topbar_html.replace('<a class="j-step" ', '<a class="j-step current" ', 1)

    vg_start = body_html.find('<div id="view-guide">') + len('<div id="view-guide">')
    vr_tag = body_html.find('<div id="view-ref"')
    vg_end = body_html.rfind('</div>', vg_start, vr_tag)
    view_guide_inner = body_html[vg_start:vg_end]

    vr_start = body_html.find('>', vr_tag) + 1
    vd_tag = body_html.find('<div id="view-dex"')
    vr_end = body_html.rfind('</div>', vr_start, vd_tag)
    view_ref_inner = body_html[vr_start:vr_end]

    lb_start = body_html.find('<div id="ls-live-bar"')
    vp_tag = body_html.find('<div id="view-profile"')
    live_bar_html = _opt_html_imgs(body_html[lb_start:vp_tag].strip())

    vp_start = body_html.find('>', vp_tag) + 1
    ft_tag = body_html.find('<footer class="footer">', vp_start)
    if ft_tag < 0:
        raise RuntimeError('Missing <footer class="footer"> after #view-profile')
    ft_end = body_html.find('</footer>', ft_tag) + len('</footer>')
    footer_html = _opt_html_imgs(body_html[ft_tag:ft_end].strip())
    vp_end = body_html.rfind('</div>', vp_start, ft_tag)
    view_profile_inner = _opt_html_imgs(body_html[vp_start:vp_end].strip())

    guide_intro_raw, guide_secs_raw = extract_section_blocks(view_guide_inner)
    ref_hdr_raw, ref_secs_raw = split_ref_sections(view_ref_inner)

    # Split guide_intro_raw so ONLY Cover + Difficulty + TOC (~23 KB, ~950 DOM nodes) are eager on boot!
    # Controls, Type Chart, Trainer's School, and Ch. 1 (436 KB, 7,300 nodes!) become virtualized sections.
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
            # For ch-1, keep its .ch-banner header visible immediately!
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
            continue  # Rendered at the very bottom of WalkthroughView after ch-13
        else:
            eager_intro_parts.append(blk_html)

    guide_secs_raw = pre_guide_secs + guide_secs_raw

    id_to_sec: dict[str, str] = {}
    guide_sections_meta: list[dict] = []
    ref_sections_meta: list[dict] = []

    def _emit_chunk(stem: str, text: str, ext: str = 'html') -> str:
        rel = f'chunks/{stem}.{sha8(text)}.{ext}'
        (pub_dir / rel).write_text(text, encoding='utf-8')
        return rel

    eager_intro_html = _opt_html_imgs('\n'.join(eager_intro_parts).strip())
    view_profile_chunk = _emit_chunk('view-profile', view_profile_inner, 'html')

    total_vblocks = 0
    total_packs = 0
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
                total_packs += 1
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

    # 5. Write external hashed JSON data bundles
    print('[5/6] Exporting JSON data bundles & Profile ES module...')
    core_payload = {
        'MAPS_META': json.loads(extract_json_const(main_js_raw, 'MAPS_META')),
        'MOVES': json.loads(extract_json_const(main_js_raw, 'MOVES')),
        'TM_STD': json.loads(extract_json_const(main_js_raw, 'TM_STD')),
        'TM_EXT': json.loads(extract_json_const(main_js_raw, 'TM_EXT')),
        'ITEMS_DB': json.loads(extract_json_const(main_js_raw, 'ITEMS_DB')),
        'ABILITIES_DB': json.loads(extract_json_const(main_js_raw, 'ABILITIES_DB')),
        'EVO_EDGES': json.loads(extract_json_const(main_js_raw, 'EVO_EDGES')),
        'trainers': json.loads(trainers_raw),
    }
    core_json = json.dumps(core_payload, separators=(',', ':'))
    dex_raw = extract_json_const(main_js_raw, 'DEX')
    dex_list = json.loads(dex_raw)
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

    (gen_dir / 'profile-engine.js').write_text(build_profile_engine_module(profile_js_raw), encoding='utf-8')

    # Unpack genuine in-game ROM B2ST animations (docs/redux/rom_ani.bin -> web/public/ani/<mkey>.b2a)
    ani_keys: list[str] = []
    rom_ani_path = REPO / 'docs' / 'redux' / 'rom_ani.bin'
    ani_dir = pub_dir / 'ani'
    if ani_dir.exists():
        shutil.rmtree(ani_dir)
    if rom_ani_path.exists():
        raw_ani = rom_ani_path.read_bytes()
        if len(raw_ani) >= 8:
            ahdr_len = struct.unpack_from('<I', raw_ani, 0)[0]
            aidx = json.loads(raw_ani[4:4 + ahdr_len].decode('utf-8'))
            adata = raw_ani[4 + ahdr_len:]
            ani_dir.mkdir(parents=True, exist_ok=True)
            for mk, span in aidx.items():
                off, ln = int(span[0]), int(span[1])
                (ani_dir / f'{mk}.b2a').write_bytes(adata[off:off + ln])
                ani_keys.append(mk)
            ani_keys.sort()

    # 6. Write compact Svelte metadata bundle
    print('[6/6] Writing web/src/generated/meta.json...')
    retyped_cnt = sum(1 for p in dex_list if p.get('r'))
    changed_cnt = sum(1 for p in dex_list if p.get('c'))
    meta = {
        'types': json.loads(extract_json_const(main_js_raw, 'TYPES')),
        'tcol': json.loads(extract_json_const(main_js_raw, 'TCOL')),
        'typeEff': json.loads(extract_json_const(main_js_raw, 'TYPE_EFF')),
        'typeUrls': type_urls,
        'catUrls': cat_urls,
        'gymBadges': json.loads(extract_json_const(main_js_raw, 'GYM_BADGES')),
        'trkTotalsInit': json.loads(extract_json_const(main_js_raw, 'TRK_TOTALS_INIT')),
        'trTidToKey': json.loads(extract_json_const(main_js_raw, 'TR_TID_TO_KEY')),
        'mapKeys': list(map_img_dict.keys()),
        'shinyKeys': list(shiny_img_dict.keys()),
        'monKeys': list(mon_img_dict.keys()),
        'aniKeys': ani_keys,
        'trSprKeys': list(tr_spr_dict.keys()),
        'itemKeys': list(item_icons_dict.keys()),
        'data': data_urls,
        'chunks': {
            'viewProfile': view_profile_chunk,
        },
        'introHtml': eager_intro_html,
        'guideSections': guide_sections_meta,
        'refHeaderHtml': _opt_html_imgs(ref_hdr_raw.strip()),
        'refSections': ref_sections_meta,
        'refSecIds': [s['id'] for s in ref_sections_meta],
        'topbarHtml': topbar_html,
        'liveBarHtml': live_bar_html,
        'footerHtml': footer_html,
        'dexCounts': {
            'total': len(dex_list),
            'retyped': retyped_cnt,
            'changed': changed_cnt,
        },
    }
    (gen_dir / 'meta.json').write_text(json.dumps(meta, separators=(',', ':')), encoding='utf-8')
    print(f'Done in {time.monotonic() - t0:.1f}s -> {web_dir}')


def main() -> None:
    ap = argparse.ArgumentParser(description='Export strategy guide assets/data/chunks into the Svelte web app.')
    ap.add_argument('--src', type=Path, default=DEFAULT_SRC)
    ap.add_argument('--web', type=Path, default=DEFAULT_WEB)
    ap.add_argument('--workers', type=int, default=min(8, os.cpu_count() or 4))
    ap.add_argument('--write-styles', action='store_true', help='Also split & write modular CSS into web/src/styles/')
    args = ap.parse_args()
    export_web_data(args.src, args.web, args.workers, write_styles=args.write_styles)


if __name__ == '__main__':
    main()
