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

    type_urls = [f'ui/{_save_ui_pub(u.split(",", 1)[1])}' for u in type_img_list]
    cat_urls = [f'ui/{_save_ui_pub(u.split(",", 1)[1])}' for u in cat_img_list]

    def _opt_html_imgs(h: str) -> str:
        def _rep(m: re.Match) -> str:
            if len(m.group(1)) < 600:
                return m.group(0)
            return f'ui/{_save_ui_pub(m.group(1))}'
        out = PNG_DATA_URI_RE.sub(_rep, h)
        out = MAPS_META_INLINE_RE.sub(r"(MAPS_META['\1']||{p:[]})", out)
        return out

    # 4. Slice Walkthrough, Reference, Topbar, LiveBar, and Profile HTML cleanly
    print('[4/6] Exporting lazy Walkthrough/Reference/Profile chunks & anchor index...')
    tb_start = body_html.find('<nav class="topbar"')
    tb_end = body_html.find('</nav>', tb_start) + len('</nav>')
    topbar_html = _opt_html_imgs(body_html[tb_start:tb_end])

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

    id_to_sec: dict[str, str] = {}
    guide_sections_meta: list[dict] = []
    ref_sections_meta: list[dict] = []

    def _emit_chunk(stem: str, html_str: str) -> str:
        rel = f'chunks/{stem}.{sha8(html_str)}.html'
        (pub_dir / rel).write_text(html_str, encoding='utf-8')
        return rel

    guide_intro_opt = _opt_html_imgs(guide_intro_raw.strip())
    guide_intro_chunk = _emit_chunk('guide-intro', guide_intro_opt)
    view_profile_chunk = _emit_chunk('view-profile', view_profile_inner)

    for sec in guide_secs_raw:
        body_opt = _opt_html_imgs(sec['bodyHtml'])
        hdr_opt = _opt_html_imgs(sec['headerHtml'])
        for aid in ID_ATTR_RE.findall(body_opt):
            if aid not in id_to_sec:
                id_to_sec[aid] = sec['id']
        chunk_rel = _emit_chunk(sec['id'], body_opt)
        guide_sections_meta.append({
            'id': sec['id'],
            'className': sec['className'],
            'style': sec['style'],
            'headerHtml': hdr_opt,
            'chunkUrl': chunk_rel,
        })

    for sec in ref_secs_raw:
        body_opt = _opt_html_imgs(sec['bodyHtml'])
        hdr_opt = _opt_html_imgs(sec['headerHtml'])
        for aid in ID_ATTR_RE.findall(body_opt):
            if aid not in id_to_sec:
                id_to_sec[aid] = sec['id']
        chunk_rel = _emit_chunk(sec['id'], body_opt)
        ref_sections_meta.append({
            'id': sec['id'],
            'className': sec['className'],
            'style': sec['style'],
            'headerHtml': hdr_opt,
            'chunkUrl': chunk_rel,
        })

    print(f'      Exported {len(guide_sections_meta)} guide chunks + {len(ref_sections_meta)} reference chunks ({len(id_to_sec):,} deep-link IDs)')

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
    id_map_json = json.dumps(id_to_sec, separators=(',', ':'))

    def _emit_data(stem: str, text: str) -> str:
        rel = f'data/{stem}.{sha8(text)}.json'
        (pub_dir / rel).write_text(text, encoding='utf-8')
        return rel

    data_urls = {
        'core': _emit_data('core', core_json),
        'dex': _emit_data('dex', dex_raw),
        'trMons': _emit_data('tr_mons', tr_mons_raw),
        'pf': _emit_data('pf', pf_data_raw),
        'idMap': _emit_data('id_map', id_map_json),
    }

    (gen_dir / 'profile-engine.js').write_text(build_profile_engine_module(profile_js_raw), encoding='utf-8')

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
        'trSprKeys': list(tr_spr_dict.keys()),
        'itemKeys': list(item_icons_dict.keys()),
        'data': data_urls,
        'chunks': {
            'guideIntro': guide_intro_chunk,
            'viewProfile': view_profile_chunk,
        },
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
