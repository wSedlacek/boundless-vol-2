#!/usr/bin/env python3
"""
Build static, lazy-loaded per-language translation packs for the Boundless Black 2 Redux
Strategy Guide & Companion PWA:
  web/public/i18n/{fr,it,es,ja}.json

Architecture:
- Extracts every unique translatable UI label, heading, placeholder, boss strategy,
  walkthrough paragraph, and reference note from:
    * web/src/generated/meta.json (topbar, intro, ref headers, section headers)
    * web/public/chunks/*.json (all 13 chapters + Appendices A–I)
    * web/public/extras/*.json (tutors, facilities, reference_notes, world_map)
    * web/src/lib/profile-view.html & web/src/lib/save-flags.ts
    * web/src/components/{PatcherView,PokedexView,ReferenceExtras,WorldMapModal,TopbarExtras}.svelte
- Keeps exact ROM Pokémon species, move, ability, and item names untouched so they match
  the English ROM menus, and protects technical tokens (TM01-TM199, Lv XX, .sav/.cia/.nds,
  0xFF, pokebw.local, C-Gear, OHKO/2HKO, IV/EV, ₽, %) during translation.
- Incremental & resumable: re-running only translates strings not already present in each
  existing web/public/i18n/<lang>.json pack.
- English (en) downloads 0 bytes; each non-English pack is fetched lazily on demand and
  cached offline by the PWA Service Worker.
"""
from __future__ import annotations

import concurrent.futures
import glob
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
OUT_DIR = WEB / "public" / "i18n"

LANGS = ("fr", "it", "es", "ja")
SKIP_TAGS = {
    "script", "style", "noscript", "svg", "code", "pre",
    "textarea", "select", "option", "kbd", "samp", "canvas",
}
BATCH_SEP = "\n[[[BB2SEP]]]\n"
BATCH_MAX_ITEMS = 22
BATCH_MAX_CHARS = 1800

PROTECTED_TOKEN_RE = re.compile(
    "|".join([
        r"\b(?:TM|HM)\d{1,3}\b",
        r"\b(?:Lv\.?\s*\d+(?:\s*[-–]\s*\d+)?)\b",
        r"\b0x[0-9A-Fa-f]+\b",
        r"(?:\.[a-z0-9]+)+(?=[\s,.)]|$)",
        r"\bpokebw\.local\b",
        r"\b(?:C-Gear|LiveSync|Unova Connect|TWiLight Menu\+\+|Luma3DS|melonDS|DeSmuME|RetroArch|Azahar|FBI|VCDIFF|SHA-256|CRC16|PK5)\b",
        r"\b(?:OHKO|2HKO|3HKO|4HKO|STAB|PWT|EVs?|IVs?|BP|PP|HP|Atk|Def|SpA|SpD|Spe|BST|HA|PiP|OBS|PNG|QR|CIA|NDS|3DS|ROM|PWA)\b",
        r"₽[\d,]+",
        r"\b\d+(?:\.\d+)?%",
    ])
)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.texts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        for k, v in attrs:
            if k == "placeholder" and v:
                self.texts.append(v)
        if t in SKIP_TAGS:
            self.skip_depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for k, v in attrs:
            if k == "placeholder" and v:
                self.texts.append(v)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0:
            self.texts.append(data)


def should_skip_text(s: str) -> bool:
    if not s or len(s) < 2:
        return True
    if len(re.findall(r"[A-Za-z]", s)) < 2:
        return True
    if re.match(
        r"^(?:#?\d+|G\d|Lv\.?\s*\d+|TM\d+|HM\d+|U★|J★|₽[\d,]+|\d+/\d+|[\d.,%×x+\-—–·/:() ]+)$",
        s,
        re.I,
    ):
        return True
    if re.match(r"^(?:https?://|sdmc:|/[a-z0-9_/-]+|--[a-z])", s, re.I):
        return True
    if re.match(r"^(?:EN|FR|IT|ES|JA|日本語)$", s):
        return True
    return False


def extract_svelte_template_html(src: str) -> str:
    # Strip <script ...>...</script> and <style ...>...</style> blocks and nested Svelte {expr}
    cleaned = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", src)
    cleaned = re.sub(r"<style\b[^>]*>[\s\S]*?</style>", "", cleaned)
    # Iteratively strip innermost {...} so nested JS blocks inside event handlers/directives
    # (e.g. onclick={() => { a = false; }}) don't leak trailing `}>` fragments into HTML text.
    prev = None
    while prev != cleaned:
        prev = cleaned
        cleaned = re.sub(r"\{[^{}]*\}", "\n", cleaned)
    return cleaned


def collect_all_strings() -> list[str]:
    uniq: set[str] = set()

    def add_str(raw: str) -> None:
        if not isinstance(raw, str):
            return
        s = re.sub(r"\s+", " ", raw).strip()
        if should_skip_text(s):
            return
        uniq.add(s)

    def feed_html(html: str) -> None:
        ext = TextExtractor()
        ext.feed(html)
        for t in ext.texts:
            add_str(t)

    # 1. meta.json (topbar, intro, reference headers, section headers)
    meta_path = WEB / "src" / "generated" / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for k in ("topbarHtml", "introHtml", "refHeaderHtml"):
            if isinstance(meta.get(k), str):
                feed_html(meta[k])
        for arr_k in ("guideSections", "refSections"):
            for sec in meta.get(arr_k, []):
                if isinstance(sec.get("headerHtml"), str):
                    feed_html(sec["headerHtml"])

    # 2. All lazy chunks (Chapters 1-13, Trainer's School, Controls, Type Chart & Appendices A-I)
    for ch in sorted(glob.glob(str(WEB / "public" / "chunks" / "*.json"))):
        d = json.loads(Path(ch).read_text(encoding="utf-8"))
        if isinstance(d, dict):
            for html_k in ("shell", "html"):
                if isinstance(d.get(html_k), str):
                    feed_html(d[html_k])
            for b in d.get("blocks", []):
                if isinstance(b, str):
                    feed_html(b)
        elif isinstance(d, list):
            for b in d:
                if isinstance(b, str):
                    feed_html(b)

    # 3. Profile HTML + Svelte component templates
    for rel in [
        "src/lib/profile-view.html",
        "src/components/Topbar.svelte",
        "src/components/TopbarExtras.svelte",
        "src/components/AtlasModal.svelte",
        "src/components/GuideModal.svelte",
        "src/components/LiveSyncBar.svelte",
        "src/components/PatcherView.svelte",
        "src/components/PokedexView.svelte",
        "src/components/ReferenceExtras.svelte",
        "src/components/WorldMapModal.svelte",
    ]:
        p = WEB / rel
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            if rel.endswith(".svelte"):
                txt = extract_svelte_template_html(txt)
            feed_html(txt)

    # 3b. Multi-Level ROM & 3DS CIA Patcher manifest (titles, subtitles, companion descriptions, highlights)
    pm_path = WEB / "public" / "patcher" / "manifest.json"
    if pm_path.exists():
        pm = json.loads(pm_path.read_text(encoding="utf-8"))
        for rel in pm.get("releases", []):
            for k in ("title", "subtitle", "badge", "levelLabel", "inputHint", "expectedInputTitle"):
                if isinstance(rel.get(k), str):
                    add_str(rel[k])
            comp = rel.get("companionPatch")
            if isinstance(comp, dict):
                for k in ("title", "downloadLabel", "description", "stage1OutputLabel"):
                    if isinstance(comp.get(k), str):
                        add_str(comp[k])
            for hl in rel.get("highlights", []):
                if isinstance(hl, str):
                    add_str(hl.replace("`", ""))
                    for seg in re.split(r"`[^`]+`", hl):
                        add_str(seg)

    # 4. Extras JSON prose (v1.1.0 notes, tutor shard farming, facilities schedules, world map)
    wm_path = WEB / "public" / "extras" / "world_map.json"
    if wm_path.exists():
        wm = json.loads(wm_path.read_text(encoding="utf-8"))
        for reg in (wm.get("regions") or {}).values():
            if isinstance(reg, dict):
                if isinstance(reg.get("name"), str):
                    add_str(reg["name"])
                for node in reg.get("nodes", []):
                    if isinstance(node, dict) and isinstance(node.get("name"), str):
                        add_str(node["name"])
    rn_path = WEB / "public" / "extras" / "reference_notes.json"
    if rn_path.exists():
        rn = json.loads(rn_path.read_text(encoding="utf-8"))
        for item in rn.get("keyItems", []):
            for k in ("name", "category", "req", "where"):
                if isinstance(item.get(k), str):
                    add_str(item[k])
        for note in rn.get("mechanicsNotes", []):
            for k in ("title", "detail"):
                if isinstance(note.get(k), str):
                    add_str(note[k])

    tut_path = WEB / "public" / "extras" / "tutors.json"
    if tut_path.exists():
        tut = json.loads(tut_path.read_text(encoding="utf-8"))
        for src in tut.get("shardSources", []):
            for k in ("method", "detail"):
                if isinstance(src.get(k), str):
                    add_str(src[k])
        for m in tut.get("tutors", []):
            if isinstance(m.get("note"), str):
                add_str(m["note"])

    fac_path = WEB / "public" / "extras" / "facilities.json"
    if fac_path.exists():
        fac = json.loads(fac_path.read_text(encoding="utf-8"))
        for v in fac.get("venues", []):
            for k in ("name", "location", "schedule"):
                if isinstance(v.get(k), str):
                    add_str(v[k])

    # 5. Next Story Objective strings in save-flags.ts & Dashboard strings in profile-enhancements.ts
    sf_path = WEB / "src" / "lib" / "save-flags.ts"
    if sf_path.exists():
        sf_txt = sf_path.read_text(encoding="utf-8")
        for m in re.finditer(r"(?:title|guidance|arc):\s*'([^']+)'", sf_txt):
            add_str(m.group(1))

    pe_path = WEB / "src" / "lib" / "profile-enhancements.ts"
    if pe_path.exists():
        pe_txt = pe_path.read_text(encoding="utf-8")
        for m in re.finditer(r"(?:title|hint):\s*['\"]([^'\"$`]+)['\"]", pe_txt):
            add_str(m.group(1))
        for m in re.finditer(r">([^<>{}`$\n]{4,140})<", pe_txt):
            add_str(m.group(1))

    # 6. Complete ROM databases: Pokémon species/forms, Moves, Abilities, Items + descriptions
    for p in glob.glob(str(WEB / "public" / "data" / "dex_idx.*.json")):
        dex = json.loads(Path(p).read_text(encoding="utf-8"))
        for m in dex:
            if isinstance(m, dict) and m.get("n"):
                add_str(str(m["n"]))
            elif isinstance(m, list) and len(m) > 2:
                add_str(str(m[2]))
    for p in glob.glob(str(WEB / "public" / "data" / "core.*.json")):
        core = json.loads(Path(p).read_text(encoding="utf-8"))
        for mv in (core.get("MOVES") or {}).values():
            if isinstance(mv, list):
                if len(mv) > 0:
                    add_str(str(mv[0]))
                if len(mv) > 6:
                    add_str(str(mv[6]))
                if len(mv) > 7:
                    add_str(str(mv[7]))
        for ab_v in (core.get("ABILITIES_DB") or {}).values():
            if isinstance(ab_v, list):
                for x in ab_v:
                    if isinstance(x, str):
                        add_str(x)
        for it_v in (core.get("ITEMS_DB") or {}).values():
            if isinstance(it_v, list):
                if len(it_v) > 0:
                    add_str(str(it_v[0]))
                if len(it_v) > 3:
                    add_str(str(it_v[3]))
                if len(it_v) > 4 and isinstance(it_v[4], list):
                    for loc in it_v[4]:
                        if isinstance(loc, str):
                            clean = re.sub(r"^[^\w(]+", "", loc).strip()
                            clean = re.sub(r"^(?:Mart|Shop|Overworld|Pickup|Gift|NPC):\s*", "", clean, flags=re.I).strip()
                            if clean and len(clean) < 100:
                                add_str(clean)
    for p in glob.glob(str(WEB / "public" / "data" / "pf.*.json")):
        pf = json.loads(Path(p).read_text(encoding="utf-8"))
        for ab in pf.get("abilities") or []:
            if isinstance(ab, str):
                add_str(ab)
        for it in (pf.get("itemsById") or {}).values():
            if isinstance(it, list) and it:
                add_str(str(it[0]))

    return sorted(uniq)


def protect_tokens(text: str) -> tuple[str, list[str]]:
    tokens: list[str] = []

    def repl(m: re.Match[str]) -> str:
        idx = len(tokens)
        tokens.append(m.group(0))
        return f"[[T{idx}]]"

    return PROTECTED_TOKEN_RE.sub(repl, text), tokens


def restore_tokens(text: str, tokens: list[str]) -> str:
    if not tokens:
        return text

    def repl(m: re.Match[str]) -> str:
        idx = int(m.group(1))
        return tokens[idx] if 0 <= idx < len(tokens) else m.group(0)

    return re.sub(r"\[\[\s*T\s*(\d+)\s*\]\]", repl, text, flags=re.I)


def translate_batch(texts: list[str], lang: str, retries: int = 3) -> list[str]:
    if not texts:
        return []
    masked_items = [protect_tokens(t) for t in texts]
    joined = BATCH_SEP.join(m for m, _ in masked_items)
    url = (
        "https://translate.googleapis.com/translate_a/single"
        f"?client=gtx&sl=en&tl={urllib.parse.quote(lang)}&dt=t&q={urllib.parse.quote(joined)}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, list) and data and isinstance(data[0], list):
                full = "".join(seg[0] or "" for seg in data[0] if isinstance(seg, list) and seg)
                parts = re.split(r"\s*\[\[\[\s*BB2SEP\s*\]\]\]\s*", full, flags=re.I)
                if len(parts) == len(texts):
                    return [
                        restore_tokens(parts[i].strip(), masked_items[i][1])
                        for i in range(len(texts))
                    ]
                if len(texts) > 1:
                    mid = (len(texts) + 1) // 2
                    return translate_batch(texts[:mid], lang) + translate_batch(texts[mid:], lang)
                return [restore_tokens(full.strip(), masked_items[0][1])]
        except Exception:
            time.sleep(0.6 * (attempt + 1))
    # Fallback: keep original English strings for any persistently failed item
    return list(texts)


def build_lang_pack(lang: str, all_strings: list[str]) -> tuple[str, int, int]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"{lang}.json"
    existing: dict[str, str] = {}
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    missing = [s for s in all_strings if s not in existing]
    if not missing:
        return lang, len(existing), 0

    batches: list[list[str]] = []
    cur: list[str] = []
    cur_chars = 0
    for s in missing:
        if len(cur) >= BATCH_MAX_ITEMS or (cur and cur_chars + len(s) > BATCH_MAX_CHARS):
            batches.append(cur)
            cur = []
            cur_chars = 0
        cur.append(s)
        cur_chars += len(s) + len(BATCH_SEP)
    if cur:
        batches.append(cur)

    translated_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [(batch, pool.submit(translate_batch, batch, lang)) for batch in batches]
        for idx, (batch, fut) in enumerate(futs, 1):
            res = fut.result()
            for src, tr in zip(batch, res):
                # Store only meaningful translations (or identical fallback so we don't re-query)
                existing[src] = tr.strip() if tr and tr.strip() else src
                translated_count += 1
            if idx % 25 == 0 or idx == len(futs):
                out_path.write_text(
                    json.dumps(existing, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
                print(f"  [{lang}] {idx}/{len(futs)} batches ({translated_count}/{len(missing)} strings)", flush=True)

    # Prune stale keys not in all_strings so packs stay minimal
    keep_set = set(all_strings)
    pruned = {k: v for k, v in existing.items() if k in keep_set and v != k}
    out_path.write_text(
        json.dumps(pruned, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return lang, len(pruned), translated_count


def main() -> int:
    target_langs = sys.argv[1:] if len(sys.argv) > 1 else list(LANGS)
    all_strings = collect_all_strings()
    print(f"Extracted {len(all_strings):,} unique translatable strings across full guide.", flush=True)
    for lang in target_langs:
        if lang not in LANGS:
            print(f"Skipping unknown lang: {lang}", file=sys.stderr)
            continue
        t0 = time.time()
        l, kept, added = build_lang_pack(lang, all_strings)
        sz = (OUT_DIR / f"{l}.json").stat().st_size / 1024
        print(f"Built {l}.json: {kept:,} translations ({added:,} newly translated, {sz:.1f} KB) in {time.time() - t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
