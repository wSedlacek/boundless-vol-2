#!/usr/bin/env python3
"""Collect, convert, and catalog BW2 & Boundless Black 2 starting saves.

Populates gitignored `build/save-collection/` + `catalog.json` (never tracked
in git) with:
  1. `fetch`: Downloads verified public BW2 `.sav`/`.dsv` files from curated
     direct-download sources (or a user-supplied `--url`), verifies CRC/format,
     optionally converts vanilla 512 KiB saves into verified 1 MiB
     `bw2-boundless-1m` saves (`--also-boundless`), and registers them in
     `catalog.json`.
  2. `import`: Imports a local `.sav`/`.dsv` file, verifies it, optionally
     converts it to `boundless-1m` or `vanilla-512k`, and registers it.
  3. `seed-milestones`: Synthesizes a full suite of CRC+SHA-256-verified
     campaign milestone starting points (Aspertia pre-Hugh through Postgame
     Champion) from verified base saves in `build/save-collection/`.
  4. `list`: Inspects every save currently in `build/save-collection/` and
     prints format, zone, badges, party summary, and integrity status.

Usage:
  python3 tools/port/collect_saves.py list
  python3 tools/port/collect_saves.py fetch --all --also-boundless
  python3 tools/port/collect_saves.py fetch --url https://... --slug my-save --also-boundless
  python3 tools/port/collect_saves.py seed-milestones
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
for _p in (str(ROOT), str(TOOLS_DIR), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import save_converter  # noqa: E402
import save_editor  # noqa: E402
import save_factory  # noqa: E402
from tools.workspace import resolve_shared_dir  # noqa: E402

USER_AGENT = "boundless-vol-2-save-collector/1.0"

# Curated direct-download public BW2 saves (no auth walls or CAPTCHAs)
PUBLIC_SAVE_SOURCES: dict[str, dict[str, Any]] = {
    "rocs-black2-collection": {
        "url": "https://raw.githubusercontent.com/ReignOfComputer/RoCs-PC/master/15%20-%20Gen%20V%20-%20B2W2%20Collection/Save%20Data/Pokemon%20Black%202.sav",
        "description": "RoC's PC public Black 2 USA Gen V collection save (512 KiB vanilla)",
        "tags": ["online", "rocs-pc", "vanilla", "progressed", "castelia"],
    },
    "rocs-white2-collection": {
        "url": "https://raw.githubusercontent.com/ReignOfComputer/RoCs-PC/master/15%20-%20Gen%20V%20-%20B2W2%20Collection/Save%20Data/Pokemon%20White%202.sav",
        "description": "RoC's PC public White 2 USA Gen V collection save (512 KiB vanilla)",
        "tags": ["online", "rocs-pc", "vanilla", "white2", "progressed"],
    },
}

# Campaign milestone starting points synthesized cleanly from a verified Boundless 1 MiB base save
# Coordinates are verified walkable global matrix tiles (see tools/nds/map_pathfinder.py)
MILESTONE_RECIPES: dict[str, dict[str, Any]] = {
    "milestone-aspertia-early": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Early Aspertia City starter team (0 badges, Lv 8)",
        "tags": ["milestone", "boundless", "aspertia", "early-game"],
        "zone": 427,
        "pos": (40.5, 0.0, 748.5),
        "badges": 0,
        "money": 15000,
        "clear_party": True,
        "add_mons": [
            "Snivy:lv=8:moves=Vine Whip,Tackle,Leer,Growth:nature=Timid:ivs=25",
            "Riolu:lv=8:moves=Quick Attack,Counter,Foresight,Endure:nature=Jolly:ivs=25",
        ],
        "give_items": ["Poké Ball:20", "Potion:15", "Super Potion:5"],
    },
    "milestone-virbank-roxie": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Virbank City pre-Roxie (1 badge, Lv 18 team)",
        "tags": ["milestone", "boundless", "virbank", "gym2"],
        "zone": 448,
        "pos": (210.5, 0.0, 669.5),
        "badges": 1,
        "money": 35000,
        "clear_party": True,
        "add_mons": [
            "Servine:lv=18:moves=Leaf Tornado,Leech Seed,Growth,Wrap:nature=Timid:ivs=28",
            "Magnemite:lv=18:moves=Thunder Shock,Sonic Boom,Thunder Wave,Metal Sound:nature=Modest:ivs=28",
            "Growlithe:lv=18:moves=Flame Wheel,Bite,Helping Hand,Reversal:nature=Adamant:ivs=28",
        ],
        "give_items": ["Great Ball:20", "Super Potion:15", "Antidote:10", "Pecha Berry:10"],
    },
    "milestone-nimbasa-elesa": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Nimbasa City pre-Elesa (3 badges, Lv 30 team)",
        "tags": ["milestone", "boundless", "nimbasa", "gym4"],
        "zone": 62,
        "pos": (409.5, 0.0, 438.5),
        "badges": 3,
        "money": 85000,
        "clear_party": True,
        "add_mons": [
            "Krokorok:lv=30:moves=Dig,Crunch,Rock Tomb,Swagger:item=Expert Belt:nature=Jolly:ivs=31",
            "Lucario:lv=30:moves=Force Palm,Bone Rush,Quick Attack,Swords Dance:item=Life Orb:nature=Adamant:ivs=31",
            "Roselia:lv=30:moves=Giga Drain,Magical Leaf,Toxic Spikes,Synthesis:nature=Modest:ivs=31",
            "Gyarados:lv=30:moves=Aqua Tail,Bite,Ice Fang,Dragon Dance:nature=Jolly:ivs=31",
        ],
        "give_items": ["Ultra Ball:20", "Hyper Potion:15", "Full Heal:10", "Super Repel:15"],
    },
    "milestone-mistralton-skyla": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Mistralton City pre-Skyla (5 badges, Lv 42 team)",
        "tags": ["milestone", "boundless", "mistralton", "gym6"],
        "zone": 107,
        "pos": (75.5, 0.0, 279.5),
        "badges": 5,
        "money": 180000,
        "clear_party": True,
        "add_mons": [
            "Magnezone:lv=42:moves=Thunderbolt,Flash Cannon,Volt Switch,Thunder Wave:item=Air Balloon:nature=Modest:ivs=31",
            "Excadrill:lv=42:moves=Earthquake,Rock Slide,Iron Head,Swords Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Starmie:lv=42:moves=Surf,Ice Beam,Psychic,Recover:item=Expert Belt:nature=Timid:ivs=31",
            "Arcanine:lv=42:moves=Flare Blitz,ExtremeSpeed,Crunch,Wild Charge:item=Leftovers:nature=Adamant:ivs=31",
        ],
        "give_items": ["Ultra Ball:30", "Hyper Potion:25", "Full Restore:10", "Max Repel:20"],
    },
    "milestone-victory-road": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Pokémon League / Victory Road (8 badges, Lv 62 team)",
        "tags": ["milestone", "boundless", "league", "late-game"],
        "zone": 137,
        "pos": (27.5, 0.0, 49.5),
        "badges": 8,
        "money": 500000,
        "clear_party": True,
        "add_mons": [
            "Garchomp:lv=62:moves=Earthquake,Dragon Claw,Stone Edge,Swords Dance:item=Life Orb:nature=Jolly:ivs=31:evs=0,252,0,0,4,252",
            "Volcarona:lv=62:moves=Fiery Dance,Bug Buzz,Giga Drain,Quiver Dance:item=Leftovers:nature=Timid:ivs=31:evs=0,0,0,252,4,252",
            "Metagross:lv=62:moves=Meteor Mash,Earthquake,Zen Headbutt,Bullet Punch:item=Choice Band:nature=Adamant:ivs=31:evs=252,252,0,0,4,0",
            "Starmie:lv=62:moves=Surf,Ice Beam,Thunderbolt,Psychic:item=Choice Specs:nature=Timid:ivs=31:evs=0,0,0,252,4,252",
            "Ferrothorn:lv=62:moves=Power Whip,Gyro Ball,Leech Seed,Stealth Rock:item=Rocky Helmet:nature=Relaxed:ivs=31:evs=252,0,252,0,4,0",
            "Hydreigon:lv=62:moves=Draco Meteor,Dark Pulse,Flamethrower,Earth Power:item=Choice Scarf:nature=Timid:ivs=31:evs=0,0,0,252,4,252",
        ],
        "give_healing_kit": True,
        "give_all_balls": 50,
    },
    "milestone-postgame-champion": {
        "base": "boundless-route19-starter",
        "description": "Milestone: Postgame Champion / Gen 6-9 showcase team (8 badges, Lv 85, full kit)",
        "tags": ["milestone", "boundless", "postgame", "gen9-showcase"],
        "zone": 427,
        "pos": (40.5, 0.0, 748.5),
        "badges": 8,
        "money": 999999,
        "clear_party": True,
        "add_mons": [
            "Garchomp:lv=85:moves=Earthquake,Dragon Claw,Fire Fang,Swords Dance:item=Life Orb:nature=Jolly:ivs=31:evs=0,252,0,0,4,252:shiny=1",
            "Greninja:lv=85:moves=Hydro Pump,Dark Pulse,Ice Beam,U-turn:item=Choice Specs:nature=Timid:ivs=31:evs=0,0,0,252,4,252",
            "Dragapult:lv=85:moves=Dragon Darts,Shadow Ball,Flamethrower,U-turn:item=Choice Scarf:nature=Naive:ivs=31:evs=0,252,0,0,4,252",
            "Tyranitar:lv=85:moves=Crunch,Stone Edge,Earthquake,Dragon Dance:item=Leftovers:nature=Jolly:ivs=31:evs=0,252,0,0,4,252",
            "Scizor:lv=85:moves=Bullet Punch,U-turn,Superpower,Swords Dance:item=Life Orb:nature=Adamant:ivs=31:evs=252,252,0,0,4,0",
            "Volcarona:lv=85:moves=Flamethrower,Bug Buzz,Giga Drain,Quiver Dance:item=Focus Sash:nature=Timid:ivs=31:evs=0,0,0,252,4,252",
        ],
        "give_healing_kit": True,
        "give_all_balls": 99,
        "give_all_tms": True,
    },
}


def get_collection_dir(override: Path | None = None) -> Path:
    if override is not None:
        override.mkdir(parents=True, exist_ok=True)
        return override.resolve()
    col = resolve_shared_dir("build/save-collection", require_file="catalog.json")
    col.mkdir(parents=True, exist_ok=True)
    return col


def load_catalog(col_dir: Path) -> dict[str, Any]:
    cat_path = col_dir / "catalog.json"
    if cat_path.is_file():
        return json.loads(cat_path.read_text(encoding="utf-8"))
    return {"schema": 1, "saves": {}}


def save_catalog(col_dir: Path, catalog: dict[str, Any]) -> None:
    cat_path = col_dir / "catalog.json"
    cat_path.write_text(json.dumps(catalog, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def register_save_bytes(
    col_dir: Path,
    *,
    slug: str,
    data: bytes,
    source: str,
    description: str,
    tags: list[str],
    force: bool = True,
) -> dict[str, Any]:
    """Verify, write into `col_dir/<slug>.sav`, and upsert `catalog.json`."""
    ver = save_converter.verify_save(data)
    if not ver["valid"]:
        raise ValueError(f"Refusing to register invalid save {slug!r}: {ver}")

    catalog = load_catalog(col_dir)
    if slug in catalog["saves"] and not force:
        return catalog["saves"][slug]

    filename = f"{slug}.sav"
    dst = col_dir / filename
    dst.write_bytes(data)

    info = save_editor.inspect_save(data)
    is_blank = bool(info.get("blank_or_invalid"))
    loc = info.get("location", {}) if not is_blank else {}
    variant = (
        "boundless-b2-debug"
        if ver["inner_schema"] in ("boundless-1m", "blank-1m")
        else "black2-debug"
    )
    entry = {
        "id": slug,
        "file": filename,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "blank": is_blank,
        "variant": variant,
        "zone_id": loc.get("zone_id"),
        "zone_name": loc.get("zone_name", "NEW_GAME" if is_blank else "UNKNOWN"),
        "pos": loc.get("pos", [0.0, 0.0, 0.0]),
        "tags": sorted(set(tags)),
        "description": description,
        "source": source,
        "added_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    catalog["saves"][slug] = entry
    save_catalog(col_dir, catalog)
    return entry


def download_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_and_register(
    col_dir: Path,
    *,
    slug: str,
    url: str,
    description: str,
    tags: list[str],
    also_boundless: bool = True,
    force: bool = True,
) -> list[dict[str, Any]]:
    raw = download_bytes(url)
    det = save_converter.detect_format(raw)
    # Strip .dsv footer if the remote source is a DeSmuME save
    if det["is_dsv"]:
        target = "boundless-1m" if det["inner_schema"].endswith("1m") else "vanilla-512k"
        raw, _ = save_converter.convert_save(raw, target)
        det = save_converter.detect_format(raw)

    entries: list[dict[str, Any]] = []
    entries.append(
        register_save_bytes(
            col_dir,
            slug=slug,
            data=raw,
            source=url,
            description=description,
            tags=tags,
            force=force,
        )
    )
    if also_boundless and det["inner_schema"] == "vanilla-512k":
        bb2_bytes, _ = save_converter.convert_save(raw, "boundless-1m")
        bb2_slug = f"{slug}-1m"
        entries.append(
            register_save_bytes(
                col_dir,
                slug=bb2_slug,
                data=bb2_bytes,
                source=f"converted:{slug}",
                description=f"{description} (converted to 1 MiB bw2-boundless-1m)",
                tags=[t for t in tags if t != "vanilla"] + ["boundless", "converted"],
                force=force,
            )
        )
    return entries


def seed_milestones(
    col_dir: Path,
    *,
    only: list[str] | None = None,
    force: bool = True,
) -> list[dict[str, Any]]:
    idx = save_editor.get_index()
    entries: list[dict[str, Any]] = []
    targets = only if only else list(MILESTONE_RECIPES.keys())

    for slug in targets:
        if slug not in MILESTONE_RECIPES:
            raise ValueError(f"Unknown milestone recipe {slug!r}")
        rec = MILESTONE_RECIPES[slug]
        base_path = save_factory._resolve_base_save(rec["base"])
        base_bytes = base_path.read_bytes()

        add_mons = [save_editor.parse_mon_spec(s, idx) for s in rec.get("add_mons", [])]
        give_items = [save_editor.parse_give_item_spec(s, idx) for s in rec.get("give_items", [])]
        f_cond = {
            "badges": rec["badges"],
            "money": rec["money"],
            "text_speed": "fast",
            "instant_ui": True,
            "battle_info": True,
            "cgear": False,
        }
        out_bytes, _ = save_editor.edit_save(
            base_bytes,
            zone=rec["zone"],
            pos=rec["pos"],
            clear_party=bool(rec.get("clear_party", False)),
            add_mons=add_mons,
            give_items=give_items,
            give_all_balls=rec.get("give_all_balls"),
            give_healing_kit=bool(rec.get("give_healing_kit", False)),
            give_all_tms=bool(rec.get("give_all_tms", False)),
            factory_conditions=f_cond,
        )
        entries.append(
            register_save_bytes(
                col_dir,
                slug=slug,
                data=out_bytes,
                source=f"milestone:{rec['base']}",
                description=rec["description"],
                tags=list(rec["tags"]),
                force=force,
            )
        )
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--collection-dir",
        type=Path,
        default=None,
        help="Override save-collection directory (default: auto-discovered build/save-collection)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="Inspect and list all saves in save-collection")
    p_list.add_argument("--json", action="store_true")

    p_fetch = sub.add_parser("fetch", help="Download public BW2 saves from online and register them")
    p_fetch.add_argument("--all", action="store_true", help="Fetch all curated public BW2 saves")
    p_fetch.add_argument("--source", action="append", default=[], help=f"Curated source key ({', '.join(sorted(PUBLIC_SAVE_SOURCES))})")
    p_fetch.add_argument("--url", default=None, help="Direct download URL for a .sav/.dsv file")
    p_fetch.add_argument("--slug", default=None, help="Catalog slug when using --url")
    p_fetch.add_argument("--description", default="", help="Description when using --url")
    p_fetch.add_argument("--tags", default="online", help="Comma-separated tags when using --url")
    p_fetch.add_argument("--also-boundless", action="store_true", help="Also convert 512 KiB vanilla saves to 1 MiB boundless-1m")

    p_imp = sub.add_parser("import", help="Import a local .sav/.dsv file into save-collection")
    p_imp.add_argument("input", type=Path)
    p_imp.add_argument("--slug", required=True)
    p_imp.add_argument("--to", default=None, help="Optional target format conversion (boundless-1m, vanilla-512k)")
    p_imp.add_argument("--description", default="")
    p_imp.add_argument("--tags", default="imported")

    p_seed = sub.add_parser("seed-milestones", help="Synthesize campaign milestone saves into save-collection")
    p_seed.add_argument("--only", action="append", default=[], help="Specific milestone slug(s) to seed")

    args = parser.parse_args()
    col_dir = get_collection_dir(args.collection_dir)

    if args.cmd == "list":
        cat = load_catalog(col_dir)
        rows = []
        for slug, meta in sorted(cat.get("saves", {}).items()):
            p = col_dir / meta.get("file", f"{slug}.sav")
            if not p.is_file():
                rows.append({"slug": slug, "missing": True})
                continue
            info = save_editor.inspect_save(p.read_bytes())
            ver = info["verification"]
            party_s = (
                ", ".join(f"{m['species_name']} Lv.{m['level']}" for m in info.get("party", []))
                if not info.get("blank_or_invalid")
                else "(blank)"
            )
            rows.append(
                {
                    "slug": slug,
                    "format": ver["format"],
                    "valid": ver["valid"],
                    "zone": info.get("location", {}).get("zone_name", "NEW_GAME"),
                    "badges": info.get("badges", 0),
                    "party": party_s,
                }
            )
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            print(f"Save collection: {col_dir} ({len(rows)} saves)")
            for r in rows:
                if r.get("missing"):
                    print(f"  {r['slug']:30s} MISSING")
                else:
                    ok = "OK" if r["valid"] else "BAD"
                    print(
                        f"  {r['slug']:30s} [{ok}] {r['format']:13s} "
                        f"badges={r['badges']} zone={r['zone']} | {r['party'][:60]}"
                    )
        return 0

    if args.cmd == "fetch":
        created: list[dict[str, Any]] = []
        if args.url:
            if not args.slug:
                parser.error("--slug is required with --url")
            tags = [t.strip() for t in args.tags.split(",") if t.strip()]
            created.extend(
                fetch_and_register(
                    col_dir,
                    slug=args.slug,
                    url=args.url,
                    description=args.description or f"Downloaded from {args.url}",
                    tags=tags,
                    also_boundless=args.also_boundless,
                )
            )
        keys = list(PUBLIC_SAVE_SOURCES.keys()) if args.all else list(args.source)
        for key in keys:
            if key not in PUBLIC_SAVE_SOURCES:
                parser.error(f"Unknown public source {key!r}; available: {sorted(PUBLIC_SAVE_SOURCES)}")
            src = PUBLIC_SAVE_SOURCES[key]
            created.extend(
                fetch_and_register(
                    col_dir,
                    slug=key,
                    url=src["url"],
                    description=src["description"],
                    tags=list(src["tags"]),
                    also_boundless=args.also_boundless,
                )
            )
        if not created:
            parser.error("Pass --all, --source KEY, or --url URL --slug SLUG")
        for e in created:
            print(f"Registered {e['id']} ({e['size_bytes']} B, zone={e['zone_name']}, sha={e['sha256'][:12]})")
        return 0

    if args.cmd == "import":
        raw = args.input.read_bytes()
        if args.to:
            raw, _ = save_converter.convert_save(raw, args.to)
        elif save_converter.detect_format(raw)["is_dsv"]:
            raw, _ = save_converter.strip_dsv_footer(raw)
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        e = register_save_bytes(
            col_dir,
            slug=args.slug,
            data=raw,
            source=str(args.input.resolve()),
            description=args.description or f"Imported from {args.input.name}",
            tags=tags,
        )
        print(f"Registered {e['id']} ({e['size_bytes']} B, zone={e['zone_name']}, sha={e['sha256'][:12]})")
        return 0

    if args.cmd == "seed-milestones":
        created = seed_milestones(col_dir, only=args.only or None)
        for e in created:
            print(f"Seeded {e['id']:30s} ({e['size_bytes']} B, zone={e['zone_name']}, sha={e['sha256'][:12]})")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
