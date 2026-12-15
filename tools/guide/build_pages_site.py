#!/usr/bin/env python3
"""Build an internet-optimized static GitHub Pages bundle from docs/redux/redux_full_guide.html.

Transforms the monolithic ~49 MB self-contained offline strategy guide into a fast,
HTTP/2-friendly static web application with zero ROM dependencies:

  - Extracts all embedded base64 PNG maps, Pokémon sprites (normal + shiny), trainer sprites,
    item icons, badges, type/category icons, and the Unova Town Map into lossless WebP files
    (and downscales oversized 128px Johto badge assets to crisp 2x retina 96px WebP).
  - Externalizes and minifies CSS into a content-hashed stylesheet (`assets/guide.<hash>.css`).
  - Splits all deferred Walkthrough chapters (Ch. 2–13, Unova Backtracking) and all Reference
    Compendium appendices (A–I) into on-demand HTML chunks (`chunks/<id>.<hash>.html`) with
    hover/focus prefetching and full deep-link anchor resolution via `data/id_map.<hash>.json`.
  - Splits large JSON payloads (`data/core.<hash>.json`, `data/dex.<hash>.json`,
    `data/tr_mons.<hash>.json`, `data/pf.<hash>.json`) and code-splits the Trainer Profile /
    LiveSync suite (`assets/profile.<hash>.js`) plus the QR decoder (`assets/jsqr.min.js`)
    so Walkthrough first paint and interactivity never wait on unused views.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent.parent
DEFAULT_SRC = REPO / 'docs' / 'redux' / 'redux_full_guide.html'
DEFAULT_OUT = REPO / 'build' / 'pages'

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
    # If a resized UI graphic (e.g., painterly Johto badge) is huge in lossless WebP,
    # compare against high-quality WebP (q=92) and pick the smaller crisp result.
    if max_dim and lossless and len(out) > 8192:
        buf_q = io.BytesIO()
        im.save(buf_q, format='WEBP', quality=quality, method=method)
        if buf_q.tell() < len(out):
            out = buf_q.getvalue()
    return out


def minify_css(css: str) -> str:
    """Single-pass tokenizer CSS minifier that safely handles apostrophes in comments & URLs in strings."""
    strings: list[str] = []
    token_re = re.compile(r'/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.S)

    def _tok(m: re.Match) -> str:
        t = m.group(0)
        if t.startswith('/*'):
            return ''
        strings.append(t)
        return f'__CSSSTR_{len(strings) - 1}__'

    s = token_re.sub(_tok, css)
    s = re.sub(r'[ \t\r\n]+', ' ', s)
    s = re.sub(r'\s*([{};,>~])\s*', r'\1', s)
    s = re.sub(r':\s+', ':', s)
    s = s.replace(';}', '}')
    for idx, val in enumerate(strings):
        s = s.replace(f'__CSSSTR_{idx}__', val)
    s = s.strip()
    if s.count('{') != s.count('}'):
        raise RuntimeError(f'Minified CSS brace mismatch: {s.count("{")} open vs {s.count("}")} close')
    return s


def extract_json_const(js: str, name: str) -> tuple[str, str]:
    """Extract a single-line `const NAME = <json>;` assignment and return (raw_json, match_text)."""
    m = re.search(rf'^const\s+{re.escape(name)}\s*=\s*(.*?);\s*$', js, flags=re.M)
    if not m:
        raise RuntimeError(f'Could not locate single-line `const {name} = ...;` in guide JS')
    return m.group(1), m.group(0)


def extract_balanced_sec_tpl(html: str) -> tuple[str, list[tuple[str, str]]]:
    """Replace each `<template class="sec-tpl">...</template>` inside `<section ... id="X">`
    with a placeholder token `__SEC_CHUNK_PLACEHOLDER:X__`, properly handling nested `<template>`."""
    out: list[str] = []
    extracted: list[tuple[str, str]] = []
    i = 0
    n = len(html)
    while i < n:
        m = SEC_TPL_OPEN_RE.search(html, i)
        if not m:
            out.append(html[i:])
            break
        start = m.start()
        out.append(html[i:start])
        # Find enclosing <section ... id="..."> immediately preceding this template
        lookback = html[max(0, start - 16000):start]
        sec_matches = list(re.finditer(r'<section\b[^>]*\bid=["\']([^"\']+)["\'][^>]*>', lookback))
        if not sec_matches:
            raise RuntimeError(f'Found sec-tpl at offset {start} with no enclosing <section id=...>')
        sec_id = sec_matches[-1].group(1)

        pos = m.end()
        depth = 1
        while depth > 0 and pos < n:
            nm = TPL_TOKEN_RE.search(html, pos)
            if not nm:
                raise RuntimeError(f'Unclosed <template class="sec-tpl"> in section #{sec_id}')
            if nm.group(0).startswith('</'):
                depth -= 1
                if depth == 0:
                    inner = html[m.end():nm.start()]
                    pos = nm.end()
                    break
            else:
                depth += 1
            pos = nm.end()

        extracted.append((sec_id, inner))
        out.append(f'__SEC_CHUNK_PLACEHOLDER:{sec_id}__')
        i = pos

    return ''.join(out), extracted


def convert_static_ref_sections_to_lazy(html: str, sec_ids: tuple[str, ...]) -> tuple[str, list[tuple[str, str]]]:
    """Convert non-lazy Reference Compendium sections (e.g. app-econ, app-secrets, app-parity-ref)
    into external lazy chunks while preserving their eyebrow + heading in index.html."""
    extracted: list[tuple[str, str]] = []
    for sid in sec_ids:
        pat = re.compile(
            rf'(<section\b[^>]*\bid="{re.escape(sid)}"[^>]*>)(\s*<div class="sec-eyebrow">.*?</div>\s*<h2[^>]*>.*?</h2>)(.*?)(</section>)',
            re.S,
        )
        m = pat.search(html)
        if not m:
            raise RuntimeError(f'Expected static Reference section #{sid} not found')
        open_tag, hdr, body_inner, close_tag = m.group(1), m.group(2), m.group(3), m.group(4)
        # Ensure `lazy-sec` class is added to the section opening tag
        if 'lazy-sec' not in open_tag:
            open_tag = re.sub(r'class="([^"]*)"', r'class="\1 lazy-sec"', open_tag, count=1)
        extracted.append((sid, body_inner))
        replacement = f'{open_tag}{hdr}__SEC_CHUNK_PLACEHOLDER:{sid}__{close_tag}'
        html = html[:m.start()] + replacement + html[m.end():]
    return html, extracted


def write_webp_batch(
    items: list[tuple[str, str, Path, int | None]],
    workers: int,
) -> tuple[int, int]:
    """Convert `(key, data_uri, dest_path, max_dim)` items to WebP in parallel.
    Returns `(png_bytes_total, webp_bytes_total)`."""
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


def replace_inline_pngs(
    text: str,
    ui_dir: Path,
    ui_cache: dict[str, str],
    url_prefix: str,
    *,
    min_b64_len: int = 600,
    max_dim_for_match=None,
) -> str:
    """Replace inline `data:image/png;base64,...` strings above `min_b64_len` with deduplicated WebP URLs."""
    def _sub(m: re.Match) -> str:
        b64 = m.group(1)
        if len(b64) < min_b64_len:
            return m.group(0)
        max_dim = max_dim_for_match(m) if max_dim_for_match else None
        cache_key = f'{sha10(b64.encode("ascii"))}_{max_dim or 0}'
        rel_name = ui_cache.get(cache_key)
        if not rel_name:
            webp = png_b64_to_webp(b64, max_dim=max_dim, lossless=True)
            fname = f'{sha10(webp)}.webp'
            (ui_dir / fname).write_bytes(webp)
            ui_cache[cache_key] = fname
            rel_name = fname
        return f'{url_prefix}{rel_name}'

    return PNG_DATA_URI_RE.sub(_sub, text)


def make_set_proxy_js(const_name: str, keys: list[str], prefix: str, suffix: str = '.webp') -> str:
    """Build a compact JS Proxy that behaves identically to a `{key: url}` dictionary."""
    keys_json = json.dumps(keys, separators=(',', ':'))
    return (
        f'const {const_name} = (() => {{\n'
        f'  const ks = new Set({keys_json});\n'
        f'  const pfx = {json.dumps(prefix)};\n'
        f'  const sfx = {json.dumps(suffix)};\n'
        f'  return new Proxy({{}}, {{\n'
        f'    get(_, k) {{ return (typeof k === "string" && ks.has(k)) ? (pfx + k + sfx) : ""; }},\n'
        f'    has(_, k) {{ return typeof k === "string" && ks.has(k); }},\n'
        f'    ownKeys() {{ return Array.from(ks); }},\n'
        f'    getOwnPropertyDescriptor(_, k) {{ return (typeof k === "string" && ks.has(k)) ? {{ enumerable: true, configurable: true, value: pfx + k + sfx }} : undefined; }}\n'
        f'  }});\n'
        f'}})();'
    )


def build_web_runtime_preamble(manifest: dict) -> str:
    """JavaScript runtime helpers for async data bundles, chunk hydration, and lazy profile/jsQR loading."""
    return f'''
// === Web Performance Runtime (Async Data Bundles, Section Chunks & On-Demand Profile/QR) ===
const __BB2_WEB = {json.dumps(manifest, separators=(',', ':'))};
const __BB2_MAP_KEYS = new Set(__BB2_WEB.mapKeys);
const __BB2_SHINY_KEYS = new Set(__BB2_WEB.shinyKeys);
const __BB2_REF_SECS = new Set(__BB2_WEB.refSecs);
const __BB2_CHUNK_PROMISES = Object.create(null);
let __bb2CorePromise = null, __bb2CoreReady = false;
let __bb2DexPromise = null, __bb2DexReady = false;
let __bb2TrMonsPromise = null, __bb2TrMonsReady = false;
let __bb2IdMapPromise = null, __bb2IdMap = null;
let __bb2ProfilePromise = null, __bb2ProfileReady = false;
let __bb2JsQrPromise = null;

function __bb2FetchJson(url) {{
  return fetch(url).then(r => {{
    if (!r.ok) throw new Error('HTTP ' + r.status + ' loading ' + url);
    return r.json();
  }});
}}

function __bb2EnsureCore() {{
  if (__bb2CoreReady) return Promise.resolve();
  if (!__bb2CorePromise) {{
    __bb2CorePromise = __bb2FetchJson(__BB2_WEB.data.core).then(d => {{
      Object.assign(MAPS_META, d.MAPS_META || {{}});
      Object.assign(MOVES, d.MOVES || {{}});
      Object.assign(TM_STD, d.TM_STD || {{}});
      Object.assign(TM_EXT, d.TM_EXT || {{}});
      Object.assign(ITEMS_DB, d.ITEMS_DB || {{}});
      Object.assign(ABILITIES_DB, d.ABILITIES_DB || {{}});
      Object.assign(EVO_EDGES, d.EVO_EDGES || {{}});
      _TRAINERS_CACHE = d.trainers || {{}};
      Object.entries(EVO_EDGES).forEach(([fromI, list]) => {{
        const fi = Number(fromI);
        list.forEach(e => {{
          const ti = e[0];
          if (!EVO_PARENTS[ti]) EVO_PARENTS[ti] = [];
          if (!EVO_PARENTS[ti].includes(fi)) EVO_PARENTS[ti].push(fi);
        }});
      }});
      __bb2CoreReady = true;
    }});
  }}
  return __bb2CorePromise;
}}

function __bb2EnsureDex() {{
  if (__bb2DexReady) return Promise.resolve();
  if (!__bb2DexPromise) {{
    __bb2DexPromise = __bb2FetchJson(__BB2_WEB.data.dex).then(arr => {{
      if (DEX.length === 0 && Array.isArray(arr)) {{
        DEX.push(...arr);
        DEX.forEach(p => {{
          DEX_BY_I[p.i] = p;
          const nk = p.n.toLowerCase().replace(/[^a-z0-9]/g, '');
          if (!(nk in DEX_BY_NAME)) DEX_BY_NAME[nk] = p.i;
          if (!DEX_BY_DEXNUM[p.d]) DEX_BY_DEXNUM[p.d] = [];
          DEX_BY_DEXNUM[p.d].push(p);
        }});
        dexFiltered = DEX;
      }}
      __bb2DexReady = true;
      if (typeof updateTrackerBtn === 'function') updateTrackerBtn();
    }});
  }}
  return __bb2DexPromise;
}}

function __bb2EnsureTrMons() {{
  if (__bb2TrMonsReady) return Promise.resolve();
  if (!__bb2TrMonsPromise) {{
    __bb2TrMonsPromise = __bb2FetchJson(__BB2_WEB.data.trMons).then(obj => {{
      _TR_MONS_CACHE = obj || {{}};
      __bb2TrMonsReady = true;
    }});
  }}
  return __bb2TrMonsPromise;
}}

function __bb2EnsureIdMap() {{
  if (__bb2IdMap) return Promise.resolve(__bb2IdMap);
  if (!__bb2IdMapPromise) {{
    __bb2IdMapPromise = __bb2FetchJson(__BB2_WEB.data.idMap).then(m => {{
      __bb2IdMap = m || {{}};
      return __bb2IdMap;
    }});
  }}
  return __bb2IdMapPromise;
}}

function __bb2LoadScript(src) {{
  return new Promise((resolve, reject) => {{
    const s = document.createElement('script');
    s.src = src;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error('Failed to load ' + src));
    document.head.appendChild(s);
  }});
}}

window.__bb2EnsureJsQr = function() {{
  if (typeof window.jsQR === 'function') return Promise.resolve();
  if (!__bb2JsQrPromise) __bb2JsQrPromise = __bb2LoadScript(__BB2_WEB.jsqr);
  return __bb2JsQrPromise;
}};

const PF_DATA = {{}};
function __bb2EnsureProfile() {{
  if (__bb2ProfileReady) return Promise.resolve();
  if (!__bb2ProfilePromise) {{
    __bb2ProfilePromise = Promise.all([
      __bb2EnsureCore(),
      __bb2EnsureDex(),
      __bb2EnsureTrMons(),
      __bb2FetchJson(__BB2_WEB.data.pf).then(d => Object.assign(PF_DATA, d || {{}})),
    ])
      .then(() => __bb2LoadScript(__BB2_WEB.profileJs))
      .then(() => {{
        __bb2ProfileReady = true;
        if (typeof window.__bb2InitProfileSuite === 'function') window.__bb2InitProfileSuite();
      }});
  }}
  return __bb2ProfilePromise;
}}

// Reference Parity helpers available immediately even before Profile JS loads
window.filterWildHeld = function(q) {{
  const s = (q || '').trim().toLowerCase();
  document.querySelectorAll('#wh-tbody tr').forEach(tr => {{
    tr.hidden = !!(s && !(tr.dataset.whq || '').includes(s));
  }});
}};
window.selectNatureCell = function(td, name, eff) {{
  document.querySelectorAll('.nat-tbl td.active').forEach(x => x.classList.remove('active'));
  td.classList.add('active');
  const out = document.getElementById('nat-readout');
  if (out) out.innerHTML = `<b>${{esc(name)}}</b> — ${{esc(eff)}}`;
}};
// Lazy stubs for Profile triggers callable from Walkthrough/Modals
window.calcLoadTrainerMon = function(tmk, side) {{
  __bb2EnsureProfile().then(() => {{
    if (typeof window.calcLoadTrainerMon === 'function' && !window.calcLoadTrainerMon.__stub) {{
      window.calcLoadTrainerMon(tmk, side);
    }}
  }});
}};
window.calcLoadTrainerMon.__stub = true;
window.setProfileTab = function(tab) {{
  __bb2EnsureProfile().then(() => {{
    if (typeof window.setProfileTab === 'function' && !window.setProfileTab.__stub) {{
      window.setProfileTab(tab);
    }}
  }});
}};
window.setProfileTab.__stub = true;

function __bb2PrefetchChunk(secId) {{
  if (!secId) return;
  const sec = document.getElementById(secId);
  if (!sec || !sec.dataset || !sec.dataset.chunk) return;
  const url = sec.dataset.chunk;
  if (!__BB2_CHUNK_PROMISES[secId]) {{
    __BB2_CHUNK_PROMISES[secId] = fetch(url).then(r => {{
      if (!r.ok) throw new Error('HTTP ' + r.status + ' loading ' + url);
      return r.text();
    }}).catch(err => {{
      delete __BB2_CHUNK_PROMISES[secId];
      throw err;
    }});
  }}
}}

// Start fetching core metadata immediately (matches <link rel="preload">)
__bb2EnsureCore().catch(() => {{}});
'''


def patch_main_js(
    main_js: str,
    *,
    mon_keys: list[str],
    tr_spr_keys: list[str],
    item_keys: list[str],
    type_urls: list[str],
    cat_urls: list[str],
    manifest: dict,
) -> str:
    """Transform extracted main guide JS for external WebP assets, external chunks, and async JSON."""
    js = main_js

    # 1. Replace inline base64 arrays/dicts with compact URL lists / Proxies
    _, m_type = extract_json_const(js, 'TYPE_IMG')
    js = js.replace(m_type, f'const TYPE_IMG = {json.dumps(type_urls, separators=(",", ":"))};', 1)

    _, m_cat = extract_json_const(js, 'CAT_IMG')
    js = js.replace(m_cat, f'const CAT_IMG = {json.dumps(cat_urls, separators=(",", ":"))};', 1)

    _, m_mon = extract_json_const(js, 'MON_IMG')
    js = js.replace(m_mon, make_set_proxy_js('MON_IMG', mon_keys, 'assets/mon/'), 1)

    _, m_tr = extract_json_const(js, 'TR_SPR_IMG')
    js = js.replace(m_tr, make_set_proxy_js('TR_SPR_IMG', tr_spr_keys, 'assets/tr/'), 1)

    _, m_item = extract_json_const(js, 'ITEM_ICONS')
    js = js.replace(m_item, make_set_proxy_js('ITEM_ICONS', item_keys, 'assets/items/'), 1)

    # 2. Replace large inline data constants with mutable empty containers populated by async fetch
    for dict_name in ('EVO_EDGES', 'MAPS_META', 'MOVES', 'TM_STD', 'TM_EXT', 'ITEMS_DB', 'ABILITIES_DB'):
        _, m_str = extract_json_const(js, dict_name)
        js = js.replace(m_str, f'const {dict_name} = {{}};', 1)

    _, m_dex = extract_json_const(js, 'DEX')
    js = js.replace(m_dex, 'const DEX = [];', 1)

    # 3. Replace getMapImg / getShinyImg / getTrainerMons / getTrainers / prewarmModalCaches
    old_getters = '''function getMapImg(k) {
  if (!_MAP_IMG_CACHE) _MAP_IMG_CACHE = _loadJsonTag('data-map-img');
  return _MAP_IMG_CACHE[String(k)] || '';
}
function getShinyImg(k) {
  if (!_SHINY_IMG_CACHE) _SHINY_IMG_CACHE = _loadJsonTag('data-shiny-img');
  return _SHINY_IMG_CACHE[k] || '';
}
function getTrainerMons() {
  if (!_TR_MONS_CACHE) _TR_MONS_CACHE = _loadJsonTag('data-tr-mons');
  return _TR_MONS_CACHE;
}
function getTrainers() {
  if (!_TRAINERS_CACHE) _TRAINERS_CACHE = _loadJsonTag('data-trainers');
  return _TRAINERS_CACHE;
}'''
    if old_getters not in js:
        raise RuntimeError('Expected getter block (getMapImg..getTrainers) not found in main JS')
    new_getters = '''function getMapImg(k) {
  const s = String(k || '');
  return __BB2_MAP_KEYS.has(s) ? ('assets/maps/' + s + '.webp') : '';
}
function getShinyImg(k) {
  const s = String(k || '');
  return __BB2_SHINY_KEYS.has(s) ? ('assets/shiny/' + s + '.webp') : '';
}
function getTrainerMons() {
  return _TR_MONS_CACHE || {};
}
function getTrainers() {
  return _TRAINERS_CACHE || {};
}'''
    js = js.replace(old_getters, new_getters, 1)

    old_prewarm = '''(function prewarmModalCaches() {
  const warm = () => {
    try { getTrainerMons(); getTrainers(); getBossByPidx(); } catch(e) {}
  };
  if ('requestIdleCallback' in window) requestIdleCallback(warm, { timeout: 1400 });
  else setTimeout(warm, 900);
})();'''
    if old_prewarm not in js:
        raise RuntimeError('Expected prewarmModalCaches block not found in main JS')
    new_prewarm = '''(function prewarmWebCaches() {
  const warm = () => {
    const saveData = !!(navigator.connection && navigator.connection.saveData);
    __bb2EnsureIdMap().catch(() => {});
    if (document.documentElement.dataset.diff && document.documentElement.dataset.diff !== 'normal') {
      __bb2EnsureTrMons().then(() => applyDiffScaling(document)).catch(() => {});
    }
    const hasSavedProfile = (() => {
      try {
        return !!(localStorage.getItem('bb2_pf_v1') || localStorage.getItem('bb2_ls_host_v1'));
      } catch (_) { return false; }
    })();
    const hasLiveParam = /(?:livesync|sync|host)=/i.test(location.search + location.hash) || !!window.POKEBW_LIVESYNC_WS;
    if (hasSavedProfile || hasLiveParam) {
      __bb2EnsureProfile().catch(() => {});
    }
    if (!saveData) {
      __bb2EnsureTrMons().catch(() => {});
      setTimeout(() => { __bb2EnsureDex().catch(() => {}); }, 600);
    }
  };
  const schedule = () => {
    if ('requestIdleCallback' in window) requestIdleCallback(warm, { timeout: 2200 });
    else setTimeout(warm, 1200);
  };
  if (document.readyState === 'complete') schedule();
  else window.addEventListener('load', schedule, { once: true });
})();'''
    js = js.replace(old_prewarm, new_prewarm, 1)

    # 4. Guard showAtlasTip / pinTooltipHtml against undefined while core.json is still in-flight
    old_show_tip = '''function showAtlasTip(e, htmlStr) {
  const am = document.getElementById('atlas-modal');'''
    if old_show_tip not in js:
        raise RuntimeError('Expected showAtlasTip not found in main JS')
    js = js.replace(
        old_show_tip,
        'function showAtlasTip(e, htmlStr) {\n  if (!htmlStr) return;\n  const am = document.getElementById(\'atlas-modal\');',
        1,
    )
    old_pin_tip = 'function pinTooltipHtml(p) {\n  const lbl = cleanPin(p.l);'
    if old_pin_tip not in js:
        raise RuntimeError('Expected pinTooltipHtml not found in main JS')
    js = js.replace(
        old_pin_tip,
        'function pinTooltipHtml(p) {\n  if (!p) return \'\';\n  const lbl = cleanPin(p.l);',
        1,
    )

    # 5. Upgrade hydrateSection / ensureTargetHydrated / scrollToAnchor for external async chunks
    old_hydrate_sec = '''function hydrateSection(sec, opts) {
  if (!sec) return false;
  const tpl = sec.querySelector(':scope > template.sec-tpl');
  if (!tpl) return false;
  const skipAnchor = _suppressAboveAnchor || (opts && opts.skipAnchor);
  const rectBefore = sec.getBoundingClientRect();
  // Only compensate if the ENTIRE section is strictly above the viewport (never when scrolling down into it!)
  const strictlyAbove = !skipAnchor && rectBefore.bottom <= 0;
  let anchorEl = null;
  let prevAnchorTop = null;
  if (strictlyAbove) {
    let cand = sec.nextElementSibling;
    while (cand && cand.getBoundingClientRect().height === 0) cand = cand.nextElementSibling;
    if (cand) {
      anchorEl = cand;
      prevAnchorTop = cand.getBoundingClientRect().top;
    }
  }
  sec.appendChild(tpl.content.cloneNode(true));
  tpl.remove();
  sec.classList.remove('lazy-sec');
  if (anchorEl && prevAnchorTop !== null) {
    // Measure ONLY the residual shift after the browser's native CSS Scroll Anchoring — zero double-compensation!
    const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
    if (Math.abs(residual) > 1) {
      window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
    }
  }
  observeLazyImgs(sec);
  _syncTrkRoot(sec);
  if (typeof applyDiffScaling === 'function') applyDiffScaling(sec);
  if (typeof applyGuideSeason === 'function') applyGuideSeason(sec);
  if (typeof syncBadgeBars === 'function') syncBadgeBars();
  if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(sec);
  if (window._refreshJourneyBar) requestAnimationFrame(() => window._refreshJourneyBar());
  return true;
}'''
    if old_hydrate_sec not in js:
        raise RuntimeError('Expected hydrateSection block not found in main JS')

    new_hydrate_sec = '''function _finishHydrateSection(sec, frag, opts) {
  const skipAnchor = _suppressAboveAnchor || (opts && opts.skipAnchor);
  const rectBefore = sec.getBoundingClientRect();
  const strictlyAbove = !skipAnchor && rectBefore.bottom <= 0;
  let anchorEl = null;
  let prevAnchorTop = null;
  if (strictlyAbove) {
    let cand = sec.nextElementSibling;
    while (cand && cand.getBoundingClientRect().height === 0) cand = cand.nextElementSibling;
    if (cand) {
      anchorEl = cand;
      prevAnchorTop = cand.getBoundingClientRect().top;
    }
  }
  const loader = sec.querySelector(':scope > .sec-chunk-loading');
  if (loader) loader.remove();
  sec.appendChild(frag);
  sec.classList.remove('lazy-sec');
  delete sec.dataset.chunk;
  delete sec.dataset.chunkLoading;
  if (anchorEl && prevAnchorTop !== null) {
    const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
    if (Math.abs(residual) > 1) {
      window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
    }
  }
  observeLazyImgs(sec);
  _syncTrkRoot(sec);
  if (typeof applyDiffScaling === 'function') {
    if (typeof getDiffMult === 'function' && getDiffMult() !== 0 && !__bb2TrMonsReady) {
      __bb2EnsureTrMons().then(() => applyDiffScaling(sec)).catch(() => {});
    } else {
      applyDiffScaling(sec);
    }
  }
  if (typeof applyGuideSeason === 'function') applyGuideSeason(sec);
  if (typeof syncBadgeBars === 'function') syncBadgeBars();
  if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(sec);
  if (window._refreshJourneyBar) requestAnimationFrame(() => window._refreshJourneyBar());
  return true;
}
function hydrateSection(sec, opts) {
  if (!sec) return Promise.resolve(false);
  const tpl = sec.querySelector(':scope > template.sec-tpl');
  if (tpl) {
    const frag = tpl.content.cloneNode(true);
    tpl.remove();
    return Promise.resolve(_finishHydrateSection(sec, frag, opts));
  }
  const chunkUrl = sec.dataset && sec.dataset.chunk;
  if (!chunkUrl) return Promise.resolve(false);
  const sid = sec.id || chunkUrl;
  if (!sec.dataset.chunkLoading) {
    sec.dataset.chunkLoading = '1';
    if (!sec.querySelector(':scope > .sec-chunk-loading')) {
      const ld = document.createElement('div');
      ld.className = 'sec-chunk-loading';
      ld.style.cssText = 'padding:22px 16px;text-align:center;color:var(--muted,#64748b);font-size:13px;font-weight:700';
      ld.textContent = 'Loading section…';
      sec.appendChild(ld);
    }
  }
  if (!__BB2_CHUNK_PROMISES[sid]) {
    __BB2_CHUNK_PROMISES[sid] = fetch(chunkUrl).then(r => {
      if (!r.ok) throw new Error('HTTP ' + r.status + ' loading ' + chunkUrl);
      return r.text();
    }).catch(err => {
      delete __BB2_CHUNK_PROMISES[sid];
      delete sec.dataset.chunkLoading;
      const ld = sec.querySelector(':scope > .sec-chunk-loading');
      if (ld) ld.textContent = 'Failed to load section — tap to retry.';
      throw err;
    });
  }
  return __BB2_CHUNK_PROMISES[sid].then(htmlStr => {
    if (!sec.dataset.chunk) return true;
    const tmp = document.createElement('template');
    tmp.innerHTML = htmlStr;
    return _finishHydrateSection(sec, tmp.content, opts);
  });
}
async function ensureTargetHydratedAsync(id) {
  let el = ensureTargetHydrated(id);
  if (el) return el;
  const map = await __bb2EnsureIdMap();
  const secId = map && map[id];
  if (secId) {
    const sec = document.getElementById(secId);
    if (sec && sec.classList.contains('lazy-sec')) {
      await hydrateSection(sec, { skipAnchor: true });
    }
    el = ensureTargetHydrated(id);
    if (el) return el;
  }
  return null;
}'''
    js = js.replace(old_hydrate_sec, new_hydrate_sec, 1)

    # 6. Make scrollToAnchor await external section chunks cleanly when target isn't in DOM yet
    old_scroll_target = '''  const token = ++_anchorJumpToken;
  _suppressAboveAnchor = true;
  let el = typeof targetOrId === 'string' ? ensureTargetHydrated(id) : targetOrId;
  if (!el) { _suppressAboveAnchor = false; return false; }'''
    if old_scroll_target not in js:
        raise RuntimeError('Expected scrollToAnchor target lookup not found in main JS')
    new_scroll_target = '''  const token = ++_anchorJumpToken;
  _suppressAboveAnchor = true;
  let el = typeof targetOrId === 'string' ? ensureTargetHydrated(id) : targetOrId;
  if (!el && typeof targetOrId === 'string' && id) {
    _suppressAboveAnchor = false;
    ensureTargetHydratedAsync(id).then(found => {
      if (found && token === _anchorJumpToken) scrollToAnchor(found, o);
    }).catch(() => {});
    return true;
  }
  if (!el) { _suppressAboveAnchor = false; return false; }
  if (el.classList && el.classList.contains('lazy-sec') && el.dataset && el.dataset.chunk) {
    _suppressAboveAnchor = false;
    hydrateSection(el, { skipAnchor: true }).then(() => {
      if (token === _anchorJumpToken) scrollToAnchor(el, o);
    }).catch(() => {});
    return true;
  }'''
    js = js.replace(old_scroll_target, new_scroll_target, 1)

    # Also update scrollToAnchor #guide-end to await ch-13 if chunked
    old_guide_end = '''    const ch13 = document.getElementById('ch-13');
    if (ch13 && ch13.classList.contains('lazy-sec')) hydrateSection(ch13, { skipAnchor: true });'''
    if old_guide_end in js:
        js = js.replace(
            old_guide_end,
            '''    const ch13 = document.getElementById('ch-13');
    if (ch13 && ch13.classList.contains('lazy-sec') && ch13.dataset && ch13.dataset.chunk) {
      _suppressAboveAnchor = false;
      hydrateSection(ch13, { skipAnchor: true }).then(() => scrollToAnchor('guide-end', o)).catch(() => {});
      return true;
    }
    if (ch13 && ch13.classList.contains('lazy-sec')) hydrateSection(ch13, { skipAnchor: true });''',
            1,
        )

    # Also make scrollToMapTrainer async-aware if trainer data isn't loaded yet
    old_smt = '''function scrollToMapTrainer(zid, tid) {
  const modal = document.getElementById('atlas-modal');
  if (isModalOpen(modal)) closeAtlasZoom();
  if (tid && typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
    openTrainerModal(tid);
    return;
  }'''
    if old_smt in js:
        js = js.replace(
            old_smt,
            '''function scrollToMapTrainer(zid, tid) {
  const modal = document.getElementById('atlas-modal');
  if (isModalOpen(modal)) closeAtlasZoom();
  if (tid && typeof openTrainerModal === 'function') {
    if (!__bb2CoreReady) { __bb2EnsureCore().then(() => scrollToMapTrainer(zid, tid)); return; }
    if (getTrainers()[String(tid)]) { openTrainerModal(tid); return; }
  }''',
            1,
        )

    # 7. Make modal openers & views seamlessly await their required JSON/JS bundles if clicked early
    modal_guards = [
        (
            'function openTrainerModal(tid, highlightTmk, restoreScroll) {',
            'function openTrainerModal(tid, highlightTmk, restoreScroll) {\n  if (!__bb2CoreReady || !__bb2TrMonsReady || !__bb2DexReady) { Promise.all([__bb2EnsureCore(), __bb2EnsureTrMons(), __bb2EnsureDex()]).then(() => openTrainerModal(tid, highlightTmk, restoreScroll)); return; }',
        ),
        (
            'function openDexModal(pidx, trMonKey, restoreScroll) {',
            'function openDexModal(pidx, trMonKey, restoreScroll) {\n  if (!__bb2CoreReady || !__bb2DexReady || (trMonKey && !__bb2TrMonsReady)) { Promise.all([__bb2EnsureCore(), __bb2EnsureDex(), trMonKey ? __bb2EnsureTrMons() : Promise.resolve()]).then(() => openDexModal(pidx, trMonKey, restoreScroll)); return; }',
        ),
        (
            'function openItemModal(itemKey, restoreScroll) {',
            'function openItemModal(itemKey, restoreScroll) {\n  if (!__bb2CoreReady || !__bb2DexReady) { Promise.all([__bb2EnsureCore(), __bb2EnsureDex()]).then(() => openItemModal(itemKey, restoreScroll)); return; }',
        ),
        (
            'function openMoveModal(mid, restoreScroll) {',
            'function openMoveModal(mid, restoreScroll) {\n  if (!__bb2CoreReady || !__bb2DexReady) { Promise.all([__bb2EnsureCore(), __bb2EnsureDex()]).then(() => openMoveModal(mid, restoreScroll)); return; }',
        ),
        (
            'function openAbilityModal(abKey, restoreScroll) {',
            'function openAbilityModal(abKey, restoreScroll) {\n  if (!__bb2CoreReady || !__bb2DexReady) { Promise.all([__bb2EnsureCore(), __bb2EnsureDex()]).then(() => openAbilityModal(abKey, restoreScroll)); return; }',
        ),
        (
            'function openAtlasZoomByZid(zid, chId, clickEv) {',
            'function openAtlasZoomByZid(zid, chId, clickEv) {\n  if (!__bb2CoreReady) { __bb2EnsureCore().then(() => openAtlasZoomByZid(zid, chId, clickEv)); return; }',
        ),
        (
            'function setAtlasVariant(zid, vKey, btnEl) {',
            'function setAtlasVariant(zid, vKey, btnEl) {\n  if (!__bb2CoreReady) { __bb2EnsureCore().then(() => setAtlasVariant(zid, vKey, btnEl)); return; }',
        ),
        (
            'function openTrackerModal(preserveScroll) {',
            'function openTrackerModal(preserveScroll) {\n  if (!__bb2DexReady) { __bb2EnsureDex().then(() => openTrackerModal(preserveScroll)); return; }',
        ),
    ]
    for needle, rep in modal_guards:
        if needle not in js:
            raise RuntimeError(f'Expected function signature not found in main JS: {needle}')
        js = js.replace(needle, rep, 1)

    # Guard applyDiffScaling so Normal mode (mult === 0) on fresh boot doesn't touch empty tr_mons,
    # and Easy/Challenge mode awaits tr_mons before updating stat cards
    old_ads = '''  const allMons = getTrainerMons();
  scope.querySelectorAll('[data-st-tmk]').forEach(box => {'''
    if old_ads not in js:
        raise RuntimeError('Expected applyDiffScaling allMons block not found')
    new_ads = '''  if (mult === 0 && !__bb2TrMonsReady) return;
  if (!__bb2TrMonsReady) {
    __bb2EnsureTrMons().then(() => applyDiffScaling(scope)).catch(() => {});
    return;
  }
  const allMons = getTrainerMons();
  scope.querySelectorAll('[data-st-tmk]').forEach(box => {'''
    js = js.replace(old_ads, new_ads, 1)

    # Guard click handler that peeks at getTrainerMons() for data-trmon cards
    old_trmon_clk = 'const tm = getTrainerMons()[trEl.dataset.trmon];'
    if old_trmon_clk in js:
        js = js.replace(
            old_trmon_clk,
            'if (!__bb2TrMonsReady) { openDexModal(0, trEl.dataset.trmon); return; }\n    const tm = getTrainerMons()[trEl.dataset.trmon];',
            1,
        )

    # 8. Make setGuideView('dex') await DEX and setGuideView('profile') await Profile suite
    old_prof_view = '''    if (typeof pfRenderAll === 'function') pfRenderAll();'''
    if old_prof_view not in js:
        raise RuntimeError('Expected pfRenderAll hook in setGuideView not found')
    js = js.replace(
        old_prof_view,
        '''    if (!__bb2ProfileReady) {
      __bb2EnsureProfile().then(() => { if (typeof pfRenderAll === 'function') pfRenderAll(); if (vProf) syncScrollEdgeFades(vProf); }).catch(() => {});
    } else if (typeof pfRenderAll === 'function') pfRenderAll();''',
        1,
    )

    old_dex_view = '''    if (DEX_FLAGS.uncaught || DEX_FLAGS.caught) dexFilter(false);
    else renderDexPage();'''
    if old_dex_view not in js:
        raise RuntimeError('Expected dex render hook in setGuideView not found')
    js = js.replace(
        old_dex_view,
        '''    if (!__bb2DexReady) {
      const dg = document.getElementById('dex-grid');
      if (dg && !dg.children.length) dg.innerHTML = '<div style="grid-column:1/-1;padding:36px 16px;text-align:center;color:var(--muted,#64748b);font-weight:700">Loading National Pokédex (1,372 entries)…</div>';
      Promise.all([__bb2EnsureCore(), __bb2EnsureDex()]).then(() => {
        if (DEX_FLAGS.uncaught || DEX_FLAGS.caught) dexFilter(false);
        else renderDexPage();
      }).catch(() => {});
    } else if (DEX_FLAGS.uncaught || DEX_FLAGS.caught) dexFilter(false);
    else renderDexPage();''',
        1,
    )

    # 9. Enhance viewForAnchor so anchors inside lazy Reference chunks resolve accurately
    old_vfa = '''  const el = document.getElementById(id);
  if (el && el.closest) {'''
    if old_vfa not in js:
        raise RuntimeError('Expected viewForAnchor DOM fallback not found')
    js = js.replace(
        old_vfa,
        '''  if (__BB2_REF_SECS.has(id) || (__bb2IdMap && __BB2_REF_SECS.has(__bb2IdMap[id]))) return 'ref';
  const el = document.getElementById(id);
  if (el && el.closest) {''',
        1,
    )

    # 10. Add TOC & link hover/focus prefetching so jumping to any chapter feels instant
    prefetch_hook = '''
// Hover/focus prefetching for chapter & appendix chunks
document.addEventListener('pointerover', e => {
  const a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
  if (!a) return;
  const id = (a.getAttribute('href') || '').slice(1);
  if (!id) return;
  const sec = document.getElementById(id);
  if (sec && sec.dataset && sec.dataset.chunk) {
    __bb2PrefetchChunk(id);
  } else if (__bb2IdMap && __bb2IdMap[id]) {
    __bb2PrefetchChunk(__bb2IdMap[id]);
  }
}, { passive: true });
'''
    js = build_web_runtime_preamble(manifest) + '\n' + js + '\n' + prefetch_hook
    return js


def patch_profile_js(profile_js: str) -> tuple[str, str]:
    """Extract embedded jsQR from profile_js and convert boot init to explicit hook."""
    # Find jsQR banner + minified IIFE
    jsqr_start = profile_js.find('/*!\n * Minified by jsDelivr')
    if jsqr_start < 0:
        jsqr_start = profile_js.find('/*\n * Minified by jsDelivr')
    if jsqr_start < 0:
        jsqr_start = profile_js.find('!function(o,e){"object"==typeof exports')
    if jsqr_start < 0:
        raise RuntimeError('Could not locate embedded jsqr.min.js inside profile JS')
    jsqr_line_end = profile_js.find('\n', profile_js.find('!function(o,e){', jsqr_start))
    if jsqr_line_end < 0:
        raise RuntimeError('Could not locate end of jsqr.min.js line inside profile JS')
    jsqr_code = profile_js[jsqr_start:jsqr_line_end + 1]
    pjs = profile_js[:jsqr_start] + profile_js[jsqr_line_end + 1:]

    # Inject on-demand jsQR loader before QR decode and QR camera start
    old_dec = '  async function lsDecodeQrBitmap(src, srcW, srcH) {'
    if old_dec not in pjs:
        raise RuntimeError('Expected lsDecodeQrBitmap in profile JS')
    pjs = pjs.replace(
        old_dec,
        old_dec + '\n    if (typeof window.jsQR !== "function" && window.__bb2EnsureJsQr) { try { await window.__bb2EnsureJsQr(); } catch (_) {} }',
        1,
    )
    old_cam = '  async function lsQrStartCamera() {'
    if old_cam not in pjs:
        raise RuntimeError('Expected lsQrStartCamera in profile JS')
    pjs = pjs.replace(
        old_cam,
        old_cam + '\n    if (typeof window.jsQR !== "function" && window.__bb2EnsureJsQr) { window.__bb2EnsureJsQr().catch(() => {}); }',
        1,
    )

    # Replace auto-init on DOMContentLoaded with explicit window.__bb2InitProfileSuite hook
    old_init = '''  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initProfileSuite);
  else initProfileSuite();'''
    if old_init not in pjs:
        raise RuntimeError('Expected profile auto-init lines not found in profile JS')
    pjs = pjs.replace(
        old_init,
        '  window.__bb2InitProfileSuite = initProfileSuite;',
        1,
    )
    return pjs, jsqr_code


def gz_size(data: bytes | str) -> int:
    if isinstance(data, str):
        data = data.encode('utf-8')
    return len(gzip.compress(data, compresslevel=6))


def build_pages_site(src_html: Path, out_dir: Path, workers: int) -> dict:
    t0 = time.monotonic()
    if not src_html.is_file():
        raise FileNotFoundError(f'Source strategy guide not found: {src_html}')

    raw = src_html.read_text(encoding='utf-8')
    orig_bytes = len(raw.encode('utf-8'))

    # Prepare clean output directories
    if out_dir.exists():
        shutil.rmtree(out_dir)
    assets_dir = out_dir / 'assets'
    maps_dir = assets_dir / 'maps'
    mon_dir = assets_dir / 'mon'
    shiny_dir = assets_dir / 'shiny'
    tr_dir = assets_dir / 'tr'
    items_dir = assets_dir / 'items'
    ui_dir = assets_dir / 'ui'
    chunks_dir = out_dir / 'chunks'
    data_dir = out_dir / 'data'
    for d in (maps_dir, mon_dir, shiny_dir, tr_dir, items_dir, ui_dir, chunks_dir, data_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Split top-level regions of the monolithic HTML
    head_end = raw.find('</head>')
    if head_end < 0:
        raise RuntimeError('Missing </head> in source HTML')
    head_html = raw[:head_end]

    head_styles = list(re.finditer(r'<style[^>]*>(.*?)</style>', head_html, flags=re.S))
    if len(head_styles) < 2:
        raise RuntimeError(f'Expected at least 2 <style> blocks in <head>, found {len(head_styles)}')
    css_match = head_styles[1]
    css_raw = css_match.group(1)

    json_tag_start = raw.find('<script type="application/json" id="data-map-img">')
    if json_tag_start < 0:
        raise RuntimeError('Missing <script type="application/json" id="data-map-img">')

    body_html = raw[head_end + len('</head>'):json_tag_start]
    tail_html = raw[json_tag_start:]

    def _extract_json_tag(tag_id: str) -> str:
        m = re.search(
            rf'<script type="application/json" id="{re.escape(tag_id)}">(.*?)</script>',
            tail_html,
            flags=re.S,
        )
        if not m:
            raise RuntimeError(f'Missing JSON script tag #{tag_id}')
        return m.group(1)

    map_img_dict: dict[str, str] = json.loads(_extract_json_tag('data-map-img'))
    shiny_img_dict: dict[str, str] = json.loads(_extract_json_tag('data-shiny-img'))
    tr_mons_raw = _extract_json_tag('data-tr-mons')
    trainers_raw = _extract_json_tag('data-trainers')

    # Main <script> is the one immediately following data-trainers
    after_trainers = tail_html.find('</script>', tail_html.find('id="data-trainers"')) + len('</script>')
    main_sc_m = re.search(r'<script>(.*?)</script>', tail_html[after_trainers:], flags=re.S)
    if not main_sc_m:
        raise RuntimeError('Missing main <script> block after JSON tags')
    full_js = main_sc_m.group(1)

    pf_marker = '\nconst PF_DATA = '
    pf_pos = full_js.find(pf_marker)
    if pf_pos < 0:
        raise RuntimeError('Missing `const PF_DATA = ` boundary in main <script>')
    main_js_raw = full_js[:pf_pos]
    pf_section = full_js[pf_pos + 1:]
    pf_line_end = pf_section.find(';\n')
    if pf_line_end < 0:
        raise RuntimeError('Could not find end of `const PF_DATA = ...;` line')
    pf_data_raw = pf_section[len('const PF_DATA = '):pf_line_end]
    profile_js_raw = pf_section[pf_line_end + 2:]

    # 2. Extract embedded JS image dicts & data blobs
    mon_img_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'MON_IMG')[0])
    tr_spr_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'TR_SPR_IMG')[0])
    item_icons_dict: dict[str, str] = json.loads(extract_json_const(main_js_raw, 'ITEM_ICONS')[0])
    type_img_list: list[str] = json.loads(extract_json_const(main_js_raw, 'TYPE_IMG')[0])
    cat_img_list: list[str] = json.loads(extract_json_const(main_js_raw, 'CAT_IMG')[0])

    # Convert all image libraries to lossless WebP in parallel
    print(f'[1/5] Converting images to lossless WebP ({workers} workers)...')
    batch: list[tuple[str, str, Path, int | None]] = []
    for k, uri in map_img_dict.items():
        batch.append((k, uri, maps_dir / f'{k}.webp', None))
    for k, uri in mon_img_dict.items():
        batch.append((k, uri, mon_dir / f'{k}.webp', None))
    for k, uri in shiny_img_dict.items():
        batch.append((k, uri, shiny_dir / f'{k}.webp', None))
    for k, uri in tr_spr_dict.items():
        batch.append((k, uri, tr_dir / f'{k}.webp', None))
    for k, uri in item_icons_dict.items():
        batch.append((k, uri, items_dir / f'{k}.webp', None))

    img_png_tot, img_webp_tot = write_webp_batch(batch, workers)
    print(
        f'      Converted {len(batch):,} sprites/maps: '
        f'{img_png_tot/1024/1024:.2f} MB PNG -> {img_webp_tot/1024/1024:.2f} MB WebP '
        f'({img_webp_tot/max(1,img_png_tot)*100:.1f}%)'
    )

    # Deduplicated UI image helper (badges, types, categories, Unova Town Map, inline HTML PNGs)
    ui_cache: dict[str, str] = {}

    def _ui_url_from_uri(uri: str, max_dim: int | None = None, prefix: str = 'assets/ui/') -> str:
        if not uri.startswith('data:image/png;base64,'):
            return uri
        b64 = uri.split(',', 1)[1]
        cache_key = f'{sha10(b64.encode("ascii"))}_{max_dim or 0}'
        fname = ui_cache.get(cache_key)
        if not fname:
            webp = png_b64_to_webp(b64, max_dim=max_dim, lossless=True)
            fname = f'{sha10(webp)}.webp'
            (ui_dir / fname).write_bytes(webp)
            ui_cache[cache_key] = fname
        return f'{prefix}{fname}'

    type_urls = [_ui_url_from_uri(u) for u in type_img_list]
    cat_urls = [_ui_url_from_uri(u) for u in cat_img_list]

    # 3. Extract CSS images (resizing oversized >96px badge art to crisp 2x 96px WebP) & minify CSS
    print('[2/5] Optimizing & externalizing CSS...')

    def _css_img_max_dim(m: re.Match) -> int | None:
        # Look back up to 80 chars to see if this is a .gb-bg-* gym badge rule
        ctx = css_raw[max(0, m.start() - 80):m.start()]
        return 96 if '.gb-bg-' in ctx else None

    css_ext = replace_inline_pngs(
        css_raw, ui_dir, ui_cache, 'ui/', min_b64_len=100, max_dim_for_match=_css_img_max_dim
    )
    css_min = minify_css(css_ext)
    css_hash = sha8(css_min)
    css_rel = f'assets/guide.{css_hash}.css'
    (out_dir / css_rel).write_text(css_min, encoding='utf-8')
    print(f'      CSS: {len(css_raw)/1024:.1f} KB inline -> {len(css_min)/1024:.1f} KB raw ({gz_size(css_min)/1024:.1f} KB gz) [{css_rel}]')

    # 4. Split deferred HTML sections & Reference Compendium into external chunks
    print('[3/5] Extracting lazy HTML chunks & building deep-link anchor index...')
    body_clean, sec_chunks = extract_balanced_sec_tpl(body_html)
    body_clean, ref_static_chunks = convert_static_ref_sections_to_lazy(
        body_clean, ('app-econ', 'app-secrets', 'app-parity-ref')
    )
    all_chunks = sec_chunks + ref_static_chunks

    # Determine which sections live inside #view-ref
    vref_start = body_clean.find('id="view-ref"')
    vdex_start = body_clean.find('id="view-dex"')
    ref_sec_ids: list[str] = []
    if vref_start >= 0 and vdex_start > vref_start:
        vref_slice = body_clean[vref_start:vdex_start]
        ref_sec_ids = re.findall(r'<section\b[^>]*\bid="([^"]+)"', vref_slice)

    id_to_sec: dict[str, str] = {}
    chunks_raw_tot = 0
    for sec_id, chunk_html in all_chunks:
        # Extract any inline PNGs > 400 bytes inside the chunk & guard MAPS_META inline hovers
        c_opt = replace_inline_pngs(chunk_html, ui_dir, ui_cache, 'assets/ui/', min_b64_len=600)
        c_opt = MAPS_META_INLINE_RE.sub(r"(MAPS_META['\1']||{p:[]})", c_opt)
        for aid in ID_ATTR_RE.findall(c_opt):
            if aid not in id_to_sec:
                id_to_sec[aid] = sec_id
        c_hash = sha8(c_opt)
        c_rel = f'chunks/{sec_id}.{c_hash}.html'
        (out_dir / c_rel).write_text(c_opt, encoding='utf-8')
        chunks_raw_tot += len(c_opt.encode('utf-8'))

        # Attach data-chunk="<url>" to the owning <section id="<sec_id>" ...> and remove placeholder
        placeholder = f'__SEC_CHUNK_PLACEHOLDER:{sec_id}__'
        assert placeholder in body_clean, f'Missing placeholder for {sec_id}'
        body_clean = body_clean.replace(placeholder, '', 1)
        sec_tag_re = re.compile(rf'(<section\b[^>]*\bid="{re.escape(sec_id)}"[^>]*)(>)')
        body_clean, n_rep = sec_tag_re.subn(rf'\1 data-chunk="{c_rel}"\2', body_clean, count=1)
        if n_rep != 1:
            raise RuntimeError(f'Failed to attach data-chunk to <section id="{sec_id}">')

    # Optimize inline PNGs in the remaining initial HTML (e.g., 50.8 KB Unova Town Map -> crisp WebP!)
    body_clean = replace_inline_pngs(body_clean, ui_dir, ui_cache, 'assets/ui/', min_b64_len=600)
    body_clean = MAPS_META_INLINE_RE.sub(r"(MAPS_META['\1']||{p:[]})", body_clean)
    # Ensure decoding="async" on externalized UI images in initial HTML
    body_clean = re.sub(
        r'(<img\b[^>]*src="assets/ui/[^"]+"(?![^>]*decoding=))',
        r'\1 decoding="async"',
        body_clean,
    )

    print(
        f'      Extracted {len(all_chunks)} external chunks ({chunks_raw_tot/1024/1024:.2f} MB raw) '
        f'& indexed {len(id_to_sec):,} deep-link anchor IDs'
    )

    # 5. Write external JSON data bundles
    print('[4/5] Writing external JSON data bundles & code-splitting JS...')
    core_payload = {
        'MAPS_META': json.loads(extract_json_const(main_js_raw, 'MAPS_META')[0]),
        'MOVES': json.loads(extract_json_const(main_js_raw, 'MOVES')[0]),
        'TM_STD': json.loads(extract_json_const(main_js_raw, 'TM_STD')[0]),
        'TM_EXT': json.loads(extract_json_const(main_js_raw, 'TM_EXT')[0]),
        'ITEMS_DB': json.loads(extract_json_const(main_js_raw, 'ITEMS_DB')[0]),
        'ABILITIES_DB': json.loads(extract_json_const(main_js_raw, 'ABILITIES_DB')[0]),
        'EVO_EDGES': json.loads(extract_json_const(main_js_raw, 'EVO_EDGES')[0]),
        'trainers': json.loads(trainers_raw),
    }
    core_json = json.dumps(core_payload, separators=(',', ':'))
    dex_json = extract_json_const(main_js_raw, 'DEX')[0]
    id_map_json = json.dumps(id_to_sec, separators=(',', ':'))

    def _write_data(stem: str, text: str) -> str:
        rel = f'data/{stem}.{sha8(text)}.json'
        (out_dir / rel).write_text(text, encoding='utf-8')
        return rel

    core_rel = _write_data('core', core_json)
    dex_rel = _write_data('dex', dex_json)
    tr_mons_rel = _write_data('tr_mons', tr_mons_raw)
    pf_rel = _write_data('pf', pf_data_raw)
    id_map_rel = _write_data('id_map', id_map_json)

    # Split profile JS + jsqr.min.js
    profile_js_patched, jsqr_code = patch_profile_js(profile_js_raw)
    jsqr_rel = f'assets/jsqr.{sha8(jsqr_code)}.min.js'
    (out_dir / jsqr_rel).write_text(jsqr_code, encoding='utf-8')

    profile_js_rel = f'assets/profile.{sha8(profile_js_patched)}.js'
    (out_dir / profile_js_rel).write_text(profile_js_patched, encoding='utf-8')

    manifest = {
        'mapKeys': list(map_img_dict.keys()),
        'shinyKeys': list(shiny_img_dict.keys()),
        'refSecs': ref_sec_ids,
        'data': {
            'core': core_rel,
            'dex': dex_rel,
            'trMons': tr_mons_rel,
            'pf': pf_rel,
            'idMap': id_map_rel,
        },
        'profileJs': profile_js_rel,
        'jsqr': jsqr_rel,
    }

    guide_js = patch_main_js(
        main_js_raw,
        mon_keys=list(mon_img_dict.keys()),
        tr_spr_keys=list(tr_spr_dict.keys()),
        item_keys=list(item_icons_dict.keys()),
        type_urls=type_urls,
        cat_urls=cat_urls,
        manifest=manifest,
    )
    guide_js_rel = f'assets/guide.{sha8(guide_js)}.js'
    (out_dir / guide_js_rel).write_text(guide_js, encoding='utf-8')

    # 6. Assemble final ultra-fast index.html
    print('[5/5] Writing index.html & .nojekyll...')
    favicon_svg = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
        "%3Ccircle cx='32' cy='32' r='30' fill='%230f172a'/%3E"
        "%3Cpath d='M6 32a26 26 0 0 1 52 0Z' fill='%23e11d48'/%3E"
        "%3Cpath d='M6 32a26 26 0 0 0 52 0Z' fill='%23f8fafc'/%3E"
        "%3Crect x='4' y='29' width='56' height='6' fill='%230f172a'/%3E"
        "%3Ccircle cx='32' cy='32' r='10' fill='%230f172a'/%3E"
        "%3Ccircle cx='32' cy='32' r='6' fill='%23f8fafc'/%3E%3C/svg%3E"
    )
    meta_tags = (
        f'<link rel="icon" type="image/svg+xml" href="{favicon_svg}">\n'
        '<meta name="description" content="Complete Official Two-Volume Strategy Guide, Interactive 3D Map Atlas, '
        'National Pokédex (1,372 entries), and Save/LiveSync Trainer Profile for Pokémon Boundless Black 2 Redux.">\n'
        '<meta property="og:title" content="Boundless Black 2 Redux — Complete Official Strategy Guide & National Pokédex">\n'
        '<meta property="og:description" content="Interactive 3D Route Atlas, Full Unova & Johto Walkthrough, '
        '1,372-Entry National Pokédex, and LiveSync Trainer Profile.">\n'
        f'<link rel="stylesheet" href="{css_rel}">\n'
        f'<link rel="preload" href="{core_rel}" as="fetch" crossorigin="anonymous">\n'
        f'<link rel="preload" href="{guide_js_rel}" as="script">\n'
    )
    new_head = head_html[:css_match.start()] + meta_tags + head_html[css_match.end():]
    index_html = (
        new_head
        + '</head>'
        + body_clean
        + f'\n<script defer src="{guide_js_rel}"></script>\n</body>\n</html>\n'
    )
    (out_dir / 'index.html').write_text(index_html, encoding='utf-8')
    (out_dir / '.nojekyll').write_text('', encoding='utf-8')

    # Compute exact payload stats
    idx_raw = len(index_html.encode('utf-8'))
    idx_gz = gz_size(index_html)
    css_gz = gz_size(css_min)
    js_gz = gz_size(guide_js)
    core_gz = gz_size(core_json)
    dex_gz = gz_size(dex_json)
    trm_gz = gz_size(tr_mons_raw)
    pf_gz = gz_size(pf_data_raw)
    prof_js_gz = gz_size(profile_js_patched)
    first_paint_gz = idx_gz + css_gz
    boot_interactive_gz = idx_gz + css_gz + js_gz + core_gz

    total_site_bytes = sum(p.stat().st_size for p in out_dir.rglob('*') if p.is_file())
    elapsed = time.monotonic() - t0

    print('\n=== GitHub Pages Build Summary ===')
    print(f'Source monolithic HTML : {orig_bytes/1024/1024:6.2f} MB raw')
    print(f'index.html             : {idx_raw/1024:6.1f} KB raw | {idx_gz/1024:6.1f} KB gz')
    print(f'{css_rel:23s}: {len(css_min)/1024:6.1f} KB raw | {css_gz/1024:6.1f} KB gz')
    print(f'{guide_js_rel:23s}: {len(guide_js)/1024:6.1f} KB raw | {js_gz/1024:6.1f} KB gz')
    print(f'{core_rel:23s}: {len(core_json)/1024:6.1f} KB raw | {core_gz/1024:6.1f} KB gz')
    print(f'Deferred on-demand     : dex={dex_gz/1024:.1f} KB gz, tr_mons={trm_gz/1024:.1f} KB gz, '
          f'profile={prof_js_gz/1024:.1f}+{pf_gz/1024:.1f} KB gz, jsQR={gz_size(jsqr_code)/1024:.1f} KB gz')
    print(f'First Paint transfer   : {first_paint_gz/1024:6.1f} KB gz (HTML + CSS)')
    print(f'Interactive boot total : {boot_interactive_gz/1024:6.1f} KB gz (HTML + CSS + JS + core JSON)')
    print(f'Total site on disk     : {total_site_bytes/1024/1024:6.2f} MB across {sum(1 for p in out_dir.rglob("*") if p.is_file()):,} files')
    print(f'Built in {elapsed:.1f}s -> {out_dir}')

    return {
        'orig_bytes': orig_bytes,
        'idx_raw': idx_raw,
        'idx_gz': idx_gz,
        'css_gz': css_gz,
        'js_gz': js_gz,
        'core_gz': core_gz,
        'first_paint_gz': first_paint_gz,
        'boot_interactive_gz': boot_interactive_gz,
        'total_site_bytes': total_site_bytes,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description='Build fast multi-file GitHub Pages bundle for the Redux Strategy Guide.')
    ap.add_argument('--src', type=Path, default=DEFAULT_SRC, help='Path to monolithic redux_full_guide.html')
    ap.add_argument('--out', type=Path, default=DEFAULT_OUT, help='Output directory for static site')
    ap.add_argument('--workers', type=int, default=min(8, os.cpu_count() or 4), help='Parallel WebP encoder threads')
    args = ap.parse_args()
    build_pages_site(args.src, args.out, args.workers)


if __name__ == '__main__':
    main()
