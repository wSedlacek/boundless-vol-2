"""Collect the English DOM strings used by the offline guide and companion."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
OUT_DIR = WEB / "public" / "i18n"

LANGS = ("fr", "it", "es", "ja")
SKIP_TAGS = {
    "script",
    "style",
    "noscript",
    "svg",
    "code",
    "pre",
    "textarea",
    "select",
    "option",
    "kbd",
    "samp",
    "canvas",
}
PROTECTED_TOKEN_RE = re.compile(
    "|".join(  # noqa: FLY002
        [
            r"\b(?:TM|HM)\d{1,3}\b",
            r"\b(?:Lv\.?\s*\d+(?:\s*[-–]\s*\d+)?)\b",
            r"\b0x[0-9A-Fa-f]+\b",
            r"(?:\.[a-z0-9]+)+(?=[\s,.)]|$)",
            r"\bpokebw\.local\b",
            r"\b(?:C-Gear|LiveSync|Unova Connect|TWiLight Menu\+\+|Luma3DS|melonDS|DeSmuME|RetroArch|Azahar|FBI|VCDIFF|SHA-256|CRC16|PK5)\b",
            r"\b(?:OHKO|2HKO|3HKO|4HKO|STAB|PWT|EVs?|IVs?|BP|PP|HP|Atk|Def|SpA|SpD|Spe|BST|HA|PiP|OBS|PNG|QR|CIA|NDS|3DS|ROM|PWA)\b",
            r"₽[\d,]+",
            r"\b\d+(?:\.\d+)?%",
        ]
    )
)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.texts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        for k, v in attrs:
            if k in ("placeholder", "title", "aria-label", "alt") and v:
                self.texts.append(v)
        if t in SKIP_TAGS:
            self.skip_depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for k, v in attrs:
            if k in ("placeholder", "title", "aria-label", "alt") and v:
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
        re.IGNORECASE,
    ):
        return True
    if re.match(r"^(?:https?://|sdmc:|/[a-z0-9_/-]+|--[a-z])", s, re.IGNORECASE):
        return True
    return bool(re.match(r"^(?:EN|FR|IT|ES|JA|日本語)$", s))


def collect_sources() -> dict[str, list[str]]:
    sources: dict[str, list[str]] = {}
    origin = "meta"

    def add_str(raw: str) -> None:
        if not isinstance(raw, str):
            return
        s = re.sub(r"\s+", " ", raw).strip()
        if should_skip_text(s):
            return
        origins = sources.setdefault(s, [])
        if origin not in origins:
            origins.append(origin)

    def feed_html(html: str) -> None:
        ext = TextExtractor()
        ext.feed(html)
        for t in ext.texts:
            add_str(t)

    # 1. meta.json (topbar, intro, reference headers, section headers)
    meta_path = WEB / "src" / "generated" / "meta.json"
    if not meta_path.exists():
        raise FileNotFoundError("Unpack guide_assets.zip first (see web/i18n/README.md)")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    for k in ("topbarHtml", "introHtml", "refHeaderHtml"):
        if meta.get(k):
            feed_html(meta[k])

    # Follow the same section and block URLs as the app. Stale files left by a
    # previous unpack must never mask a missing chunk or become translation work.
    def feed_chunk(url):
        data = json.loads((WEB / "public" / url).read_text(encoding="utf-8"))
        if isinstance(data, list):
            blocks = data
        else:
            for field in ("shell", "html"):
                if data.get(field):
                    feed_html(data[field])
            blocks = data.get("blocks", [])
        for block in blocks:
            if isinstance(block, str):
                feed_html(block)
        if isinstance(data, dict):
            for pack in data.get("packs", []):
                feed_chunk(pack["url"])

    for sec in meta["guideSections"] + meta["refSections"]:
        origin = sec["id"]
        if sec.get("headerHtml"):
            feed_html(sec["headerHtml"])
        if sec.get("chunkUrl"):
            feed_chunk(sec["chunkUrl"])

    origin = "unwritten-route-tactics"
    for row in json.loads((WEB / "src/lib/unwritten-parties.json").read_text()).values():
        if advice := row.get("tough"):
            for text in (advice["title"], advice["plan"], *advice["responses"]):
                add_str(text)

    # ProfileTools is now parsed by scripts/localize.ts with the other Svelte views.
    origin = "patcher"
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
    origin = "world-map"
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
    origin = "reference-notes"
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

    origin = "tutors"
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

    origin = "facilities"
    fac_path = WEB / "public" / "extras" / "facilities.json"
    if fac_path.exists():
        fac = json.loads(fac_path.read_text(encoding="utf-8"))
        for v in fac.get("venues", []):
            for k in ("name", "location", "schedule"):
                if isinstance(v.get(k), str):
                    add_str(v[k])

    # 5. Next Story Objective strings in save-flags.ts & Dashboard strings in profile-enhancements.ts
    origin = "save-flags"
    sf_path = WEB / "src" / "lib" / "save-flags.ts"
    if sf_path.exists():
        sf_txt = sf_path.read_text(encoding="utf-8")
        for m in re.finditer(r"(?:title|guidance|arc):\s*'([^']+)'", sf_txt):
            add_str(m.group(1))

    origin = "profile-enhancements"
    pe_path = WEB / "src" / "lib" / "profile-enhancements.ts"
    if pe_path.exists():
        pe_txt = pe_path.read_text(encoding="utf-8")
        for m in re.finditer(r"(?:title|hint):\s*['\"]([^'\"$`]+)['\"]", pe_txt):
            add_str(m.group(1))
        for m in re.finditer(r"(?<!=)>([^<>{}`$\n]{4,140})<(?!<)", pe_txt):
            add_str(m.group(1))

    origin = "rom"
    # 6. Complete ROM databases: Pokémon species/forms, Moves, Abilities, Items + descriptions
    p = WEB / "public" / meta["data"]["dexIdx"]
    dex = json.loads(Path(p).read_text(encoding="utf-8"))
    for m in dex:
        if isinstance(m, dict) and m.get("n"):
            add_str(str(m["n"]))
        elif isinstance(m, list) and len(m) > 2:
            add_str(str(m[2]))
    p = WEB / "public" / meta["data"]["core"]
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
                        clean = re.sub(
                            r"^(?:Mart|Shop|Overworld|Pickup|Gift|NPC):\s*",
                            "",
                            clean,
                            flags=re.IGNORECASE,
                        ).strip()
                        if clean and len(clean) < 100:
                            add_str(clean)
    p = WEB / "public" / meta["data"]["pf"]
    pf = json.loads(Path(p).read_text(encoding="utf-8"))
    for ab in pf.get("abilities") or []:
        if isinstance(ab, str):
            add_str(ab)
    for it in (pf.get("itemsById") or {}).values():
        if isinstance(it, list) and it:
            add_str(str(it[0]))
    return sources


if __name__ == "__main__":
    import sys

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.guide.localization import main

    main(["translate", *sys.argv[1:]])
