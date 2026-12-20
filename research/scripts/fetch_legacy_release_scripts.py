#!/usr/bin/env python3
"""
Fetch and format YouTube English transcripts (with official chapter headers
and timestamps) for all official Pokémon Legacy ROM hack release and update
videos by SmithPlays Pokémon (@smithplayspokemon).

Outputs are written to the gitignored cache directory:
    research/sources/legacy_release_scripts/

Usage:
    PYTHONPATH=. python3 research/scripts/fetch_legacy_release_scripts.py
"""
import html as htmllib
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

OUT_DIR = os.path.join("research", "sources", "legacy_release_scripts")

VIDEOS = [
    ("01_crystal_legacy_release", "oeJBVY3z_uE", "Mainline Release", "Pokémon Crystal Legacy"),
    ("02_yellow_legacy_release", "jTH2fVqHPwc", "Mainline Release", "Pokémon Yellow Legacy"),
    ("03_emerald_legacy_release", "jUHGejDvuNM", "Mainline Release", "Pokémon Emerald Legacy"),
    ("04_xy_legacy_release", "tRPvlP5pdD0", "Mainline Release", "Pokémon X & Y Legacy"),
    ("05_stadium_legacy_release", "DWyI7ghfOog", "Companion Release (Short)", "Pokémon Stadium Legacy"),
    ("06_crystal_legacy_v1_1_update", "UbXzAWEVOrY", "Update Release (Short)", "Pokémon Crystal Legacy v1.1"),
    ("07_crystal_legacy_v1_2_update", "7ojafJ5Xg4U", "Update Release", "Pokémon Crystal Legacy v1.2"),
    ("08_crystal_legacy_v1_3_update", "hRXrRQ3A3MQ", "Update Release (Short)", "Pokémon Crystal Legacy v1.3"),
]


def post_innertube(video_id: str) -> dict:
    url = "https://www.youtube.com/youtubei/v1/player?prettyPrint=false"
    payload = {
        "context": {
            "client": {
                "clientName": "ANDROID",
                "clientVersion": "20.10.38",
            }
        },
        "videoId": video_id,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "com.google.android.youtube/20.10.38 (Linux; U; Android 14)",
        },
    )
    return json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))


def get_publish_date(video_id: str) -> str:
    req = urllib.request.Request(
        f"https://www.youtube.com/watch?v={video_id}",
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
    )
    page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")
    match = re.search(r'"publishDate":"(\d{4}-\d{2}-\d{2})', page)
    return match.group(1) if match else "Unknown"


def ts_to_sec(ts: str) -> int:
    parts = [int(p) for p in ts.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def fmt_sec(sec: float) -> str:
    total = int(sec)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def parse_timedtext(xml_text: str) -> list[tuple[float, str]]:
    root = ET.fromstring(xml_text)
    segments = []
    for p in root.findall(".//p"):
        raw = "".join(p.itertext())
        text = re.sub(r"\s+", " ", htmllib.unescape(raw)).strip()
        if not text:
            continue
        t_ms = int(p.attrib.get("t", "0"))
        segments.append((t_ms / 1000.0, text))
    return segments


def group_into_paragraphs(segments: list[tuple[float, str]], target_words: int = 110) -> list[tuple[float, str]]:
    paras = []
    cur_start = None
    cur_parts = []
    cur_words = 0

    for t_sec, text in segments:
        if cur_start is None:
            cur_start = t_sec
        cur_parts.append(text)
        cur_words += len(text.split())
        ends_sentence = bool(re.search(r'[.!?]["\')\]]?$', text))
        if (cur_words >= target_words and ends_sentence) or cur_words >= 180:
            paras.append((cur_start, " ".join(cur_parts)))
            cur_start = None
            cur_parts = []
            cur_words = 0

    if cur_parts:
        paras.append((cur_start, " ".join(cur_parts)))
    return paras


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    summary_rows = []

    for slug, vid, category, game_label in VIDEOS:
        data = post_innertube(vid)
        vd = data.get("videoDetails", {})
        title = vd.get("title", "")
        author = vd.get("author", "SmithPlays Pokémon")
        length_sec = int(vd.get("lengthSeconds", "0"))
        desc = vd.get("shortDescription", "")
        pub_date = get_publish_date(vid)

        raw_chapters = re.findall(r"(?m)^(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:]?\s*(.+)$", desc)
        chapters = []
        for ts_str, ch_title in raw_chapters:
            sec = ts_to_sec(ts_str)
            ch_clean = ch_title.strip(" -–—")
            if ch_clean and sec <= length_sec:
                chapters.append((sec, ch_clean))
        chapters = sorted(dict(chapters).items())

        tracks = data.get("captions", {}).get("playerCaptionsTracklistRenderer", {}).get("captionTracks", [])
        en_tracks = [t for t in tracks if t.get("languageCode") == "en"]
        en_tracks.sort(key=lambda t: 0 if t.get("kind") != "asr" else 1)
        if not en_tracks:
            print(f"WARNING: No English captions for {slug} ({vid})")
            continue

        chosen = en_tracks[0]
        cap_kind = "Manual" if chosen.get("kind") != "asr" else "Auto-generated (English)"
        xml_text = urllib.request.urlopen(chosen["baseUrl"], timeout=30).read().decode("utf-8")
        segments = parse_timedtext(xml_text)
        word_count = len(" ".join(t for _, t in segments).split())

        out_lines = [
            f"# {game_label} — {title}",
            "",
            f"- **Category:** {category}",
            f"- **Channel:** {author}",
            f"- **YouTube URL:** https://www.youtube.com/watch?v={vid}",
            f"- **Publish Date:** {pub_date}",
            f"- **Duration:** {fmt_sec(length_sec)}",
            f"- **Word Count:** {word_count:,}",
            f"- **Transcript Source:** YouTube {cap_kind} Captions",
            "",
        ]

        if chapters:
            out_lines.append("## Chapters")
            out_lines.append("")
            for sec, ch_title in chapters:
                out_lines.append(f"- [`{fmt_sec(sec)}`](https://www.youtube.com/watch?v={vid}&t={sec}s) — {ch_title}")
            out_lines.extend(["", "---", ""])

            for idx, (ch_start, ch_title) in enumerate(chapters):
                ch_end = chapters[idx + 1][0] if idx + 1 < len(chapters) else float("inf")
                if idx == 0:
                    ch_segs = [s for s in segments if s[0] < ch_end]
                else:
                    ch_segs = [s for s in segments if ch_start <= s[0] < ch_end]
                out_lines.append(f"## [{fmt_sec(ch_start)}] {ch_title}")
                out_lines.append("")
                for p_start, p_text in group_into_paragraphs(ch_segs):
                    out_lines.append(f"**[{fmt_sec(p_start)}]** {p_text}")
                    out_lines.append("")
        else:
            out_lines.extend(["## Transcript", ""])
            for p_start, p_text in group_into_paragraphs(segments):
                out_lines.append(f"**[{fmt_sec(p_start)}]** {p_text}")
                out_lines.append("")

        out_path = os.path.join(OUT_DIR, f"{slug}.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(out_lines))

        summary_rows.append(
            {
                "file": f"{slug}.md",
                "game": game_label,
                "category": category,
                "title": title,
                "vid": vid,
                "date": pub_date,
                "duration": fmt_sec(length_sec),
                "words": word_count,
                "chapters": len(chapters),
            }
        )
        print(f"Wrote {out_path} ({word_count:,} words, {len(chapters)} chapters)")

    idx_lines = [
        "# Pokémon Legacy ROM Hack Release Video Scripts",
        "",
        "Complete YouTube English transcripts (formatted with chapter headers and timestamps) for all official Pokémon Legacy ROM hack release videos by **SmithPlays Pokémon** (`@smithplayspokemon`), plus companion/update release videos.",
        "",
        "## Index",
        "",
        "| # | Game / Release | Category | Date | Duration | Words | Chapters | Video | Script File |",
        "|---|---|---|---|---:|---:|---:|---|---|",
    ]
    for i, r in enumerate(summary_rows, 1):
        idx_lines.append(
            f"| {i} | **{r['game']}** | {r['category']} | {r['date']} | {r['duration']} | {r['words']:,} | {r['chapters']} | [{r['title']}](https://www.youtube.com/watch?v={r['vid']}) | [{r['file']}]({r['file']}) |"
        )
    idx_lines.append("")

    index_path = os.path.join(OUT_DIR, "README.md")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("\n".join(idx_lines))
    print(f"Wrote {index_path}")


if __name__ == "__main__":
    main()
