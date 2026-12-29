#!/usr/bin/env python3
"""Fetch and convert official Ken Sugimori Pokemon artwork into compact WebP assets.

Downloads official-artwork PNGs from the PokeAPI sprites repository, resizes each
illustration cleanly to fit within 320x320 while preserving alpha transparency,
and encodes quality-90 WebP files under ``web/public/art/``.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

try:
    from PIL import Image
except ImportError:  # pragma: no cover - fallback when Pillow is absent
    Image = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "web" / "public" / "art"
BASE_ARTWORK_URL = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/other/official-artwork/{art_id}.png"
)
MAX_DIMENSION = 320
WEBP_QUALITY = 90

# Curated editorial key art: Unova story/chapters, all Legendaries/Mythicals/UBs/Paradox,
# all Gen 1-9 starters & final evolutions, and iconic Boss Aces / Gifts / Fan Favorites.
EDITORIAL_ART_MANIFEST: tuple[tuple[str, int], ...] = (
    # Unova Story & Chapter Key Art
    ("kyurem-black", 10022),
    ("kyurem-white", 10023),
    ("kyurem", 646),
    ("reshiram", 643),
    ("zekrom", 644),
    ("snivy", 495),
    ("tepig", 498),
    ("oshawott", 501),
    ("servine", 496),
    ("pignite", 499),
    ("dewott", 502),
    ("serperior", 497),
    ("emboar", 500),
    ("samurott", 503),
    ("lucario", 448),
    ("zoroark", 571),
    ("volcarona", 637),
    ("haxorus", 612),
    ("hydreigon", 635),
    ("excadrill", 530),
    ("genesect", 649),
    ("victini", 494),
    ("keldeo", 647),
    ("meloetta", 648),
    # Gym / Champion / Postgame / Johto Key Art
    ("stoutland", 508),
    ("scolipede", 545),
    ("leavanny", 542),
    ("zebstrika", 523),
    ("swanna", 581),
    ("jellicent", 593),
    ("cobalion", 638),
    ("terrakion", 639),
    ("virizion", 640),
    ("lugia", 249),
    ("ho-oh", 250),
    ("suicune", 245),
    ("mewtwo", 150),
    ("rayquaza", 384),
    ("pikachu", 25),
    ("tyranitar", 248),
    ("dragonite", 149),
    ("ampharos", 181),
    ("scizor", 212),
    ("gengar", 94),
    ("kingdra", 230),
    # Kanto & Sinnoh Chapter Key Art
    ("starmie", 121),
    ("alakazam", 65),
    ("arcanine", 59),
    ("cranidos", 408),
    ("roserade", 407),
    ("mawile", 303),
    ("glalie", 362),
    ("raichu", 26),
    ("weavile", 461),
    # Legendaries, Mythicals, Ultra Beasts, Paradox & Special Forms (Gen 1-9)
    ("articuno", 144),
    ("zapdos", 145),
    ("moltres", 146),
    ("articuno-galar", 10169),
    ("zapdos-galar", 10170),
    ("moltres-galar", 10171),
    ("mew", 151),
    ("raikou", 243),
    ("entei", 244),
    ("celebi", 251),
    ("regirock", 377),
    ("regice", 378),
    ("registeel", 379),
    ("latias", 380),
    ("latios", 381),
    ("kyogre", 382),
    ("groudon", 383),
    ("jirachi", 385),
    ("deoxys", 386),
    ("uxie", 480),
    ("mesprit", 481),
    ("azelf", 482),
    ("dialga", 483),
    ("palkia", 484),
    ("heatran", 485),
    ("regigigas", 486),
    ("giratina", 487),
    ("giratina-origin", 10007),
    ("cresselia", 488),
    ("phione", 489),
    ("manaphy", 490),
    ("darkrai", 491),
    ("shaymin", 492),
    ("arceus", 493),
    ("tornadus", 641),
    ("thundurus", 642),
    ("landorus", 645),
    ("floette-eternal", 10061),
    ("xerneas", 716),
    ("yveltal", 717),
    ("zygarde", 718),
    ("diancie", 719),
    ("hoopa", 720),
    ("volcanion", 721),
    ("type-null", 772),
    ("silvally", 773),
    ("tapu-koko", 785),
    ("tapu-lele", 786),
    ("tapu-bulu", 787),
    ("tapu-fini", 788),
    ("cosmog", 789),
    ("cosmoem", 790),
    ("solgaleo", 791),
    ("lunala", 792),
    ("nihilego", 793),
    ("buzzwole", 794),
    ("pheromosa", 795),
    ("xurkitree", 796),
    ("celesteela", 797),
    ("kartana", 798),
    ("guzzlord", 799),
    ("necrozma", 800),
    ("magearna", 801),
    ("marshadow", 802),
    ("poipole", 803),
    ("naganadel", 804),
    ("stakataka", 805),
    ("blacephalon", 806),
    ("zeraora", 807),
    ("meltan", 808),
    ("melmetal", 809),
    ("zacian", 888),
    ("zamazenta", 889),
    ("eternatus", 890),
    ("kubfu", 891),
    ("urshifu", 892),
    ("zarude", 893),
    ("regieleki", 894),
    ("regidrago", 895),
    ("glastrier", 896),
    ("spectrier", 897),
    ("calyrex", 898),
    ("enamorus", 905),
    ("wo-chien", 1001),
    ("chien-pao", 1002),
    ("ting-lu", 1003),
    ("chi-yu", 1004),
    ("koraidon", 1007),
    ("miraidon", 1008),
    ("walking-wake", 1009),
    ("iron-leaves", 1010),
    ("okidogi", 1014),
    ("munkidori", 1015),
    ("fezandipiti", 1016),
    ("ogerpon", 1017),
    ("gouging-fire", 1020),
    ("raging-bolt", 1021),
    ("iron-boulder", 1022),
    ("iron-crown", 1023),
    ("terapagos", 1024),
    ("pecharunt", 1025),
    # Gen 1-9 Starters & Final Evolutions (Gen 5 already above)
    ("bulbasaur", 1),
    ("venusaur", 3),
    ("charmander", 4),
    ("charizard", 6),
    ("squirtle", 7),
    ("blastoise", 9),
    ("chikorita", 152),
    ("bayleef", 153),
    ("meganium", 154),
    ("cyndaquil", 155),
    ("typhlosion", 157),
    ("totodile", 158),
    ("feraligatr", 160),
    ("treecko", 252),
    ("sceptile", 254),
    ("torchic", 255),
    ("combusken", 256),
    ("blaziken", 257),
    ("mudkip", 258),
    ("swampert", 260),
    ("turtwig", 387),
    ("torterra", 389),
    ("chimchar", 390),
    ("infernape", 392),
    ("piplup", 393),
    ("empoleon", 395),
    ("chespin", 650),
    ("chesnaught", 652),
    ("fennekin", 653),
    ("delphox", 655),
    ("froakie", 656),
    ("frogadier", 657),
    ("greninja", 658),
    ("rowlet", 722),
    ("decidueye", 724),
    ("litten", 725),
    ("incineroar", 727),
    ("popplio", 728),
    ("primarina", 730),
    ("grookey", 810),
    ("rillaboom", 812),
    ("scorbunny", 813),
    ("cinderace", 815),
    ("sobble", 816),
    ("inteleon", 818),
    ("sprigatito", 906),
    ("meowscarada", 908),
    ("fuecoco", 909),
    ("skeledirge", 911),
    ("quaxly", 912),
    ("quaquaval", 914),
    # Iconic Boss Aces, Gift/Static Pokemon & Fan Favorites
    ("pidgeot", 18),
    ("magikarp", 129),
    ("gyarados", 130),
    ("lapras", 131),
    ("eevee", 133),
    ("snorlax", 143),
    ("dratini", 147),
    ("quilava", 156),
    ("mareep", 179),
    ("sudowoodo", 185),
    ("wooper", 194),
    ("steelix", 208),
    ("heracross", 214),
    ("slugma", 218),
    ("houndoom", 229),
    ("tyrogue", 236),
    ("miltank", 241),
    ("taillow", 276),
    ("gardevoir", 282),
    ("salamence", 373),
    ("metagross", 376),
    ("pachirisu", 417),
    ("happiny", 440),
    ("spiritomb", 442),
    ("gible", 443),
    ("garchomp", 445),
    ("riolu", 447),
    ("magnezone", 462),
    ("togekiss", 468),
    ("mamoswine", 473),
    ("rotom", 479),
    ("musharna", 518),
    ("krookodile", 553),
    ("crustle", 558),
    ("zorua", 570),
    ("cinccino", 573),
    ("reuniclus", 579),
    ("deerling", 585),
    ("klinklang", 601),
    ("eelektross", 604),
    ("chandelure", 609),
    ("mienshao", 620),
    ("bisharp", 625),
    ("braviary", 628),
    ("mandibuzz", 630),
    ("larvesta", 636),
    ("aegislash", 681),
    ("mimikyu", 778),
    ("runerigus", 867),
    ("dragapult", 887),
    ("tinkaton", 959),
    ("annihilape", 979),
    ("kingambit", 983),
    ("baxcalibur", 998),
)


def download_png(art_id: int, timeout: float = 30.0) -> bytes:
    url = BASE_ARTWORK_URL.format(art_id=art_id)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "pokemon-unwritten-editorial-art-fetcher/1.0"},
    )
    last_error: Exception | None = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read()
                if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError(f"Unexpected payload for art_id={art_id}: not a PNG")
                return data
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last_error = exc
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def encode_webp_with_pil(png_bytes: bytes, dest: Path, max_dim: int, quality: int) -> tuple[int, int]:
    assert Image is not None
    with Image.open(BytesIO(png_bytes)) as img:
        rgba = img.convert("RGBA")
        # Trim transparent outer margins lightly? Keep official canvas proportions cleanly scaled.
        rgba.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        width, height = rgba.size
        tmp_path = dest.with_suffix(".tmp.webp")
        rgba.save(tmp_path, format="WEBP", quality=quality, method=6, exact=False)
        tmp_path.replace(dest)
        return width, height


def encode_webp_with_cli(png_bytes: bytes, dest: Path, max_dim: int, quality: int) -> None:
    cwebp = shutil.which("cwebp")
    ffmpeg = shutil.which("ffmpeg")

    with tempfile.TemporaryDirectory() as tmpdir:
        src_png = Path(tmpdir) / "source.png"
        src_png.write_bytes(png_bytes)
        tmp_webp = Path(tmpdir) / "out.webp"

        if cwebp:
            cmd = [
                cwebp,
                "-quiet",
                "-q",
                str(quality),
                "-m",
                "6",
                "-resize",
                str(max_dim),
                "0",
                str(src_png),
                "-o",
                str(tmp_webp),
            ]
        elif ffmpeg:
            cmd = [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(src_png),
                "-vf",
                f"scale='min({max_dim},iw)':'min({max_dim},ih)':force_original_aspect_ratio=decrease:flags=lanczos",
                "-c:v",
                "libwebp",
                "-quality",
                str(quality),
                "-compression_level",
                "6",
                str(tmp_webp),
            ]
        else:
            raise RuntimeError("No WebP encoder available (install Pillow, cwebp, or ffmpeg).")

        subprocess.run(cmd, check=True)
        shutil.copy2(tmp_webp, dest)


def fetch_one(slug: str, art_id: int, out_dir: Path, max_dim: int, quality: int, force: bool) -> tuple[str, int, bool]:
    dest = out_dir / f"{slug}.webp"
    if dest.exists() and dest.stat().st_size > 0 and not force:
        return slug, dest.stat().st_size, False

    png_bytes = download_png(art_id)
    if Image is not None:
        encode_webp_with_pil(png_bytes, dest, max_dim=max_dim, quality=quality)
    else:
        encode_webp_with_cli(png_bytes, dest, max_dim=max_dim, quality=quality)

    return slug, dest.stat().st_size, True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for WebP files")
    parser.add_argument("--max-dim", type=int, default=MAX_DIMENSION, help="Maximum width/height in pixels")
    parser.add_argument("--quality", type=int, default=WEBP_QUALITY, help="Lossy WebP quality (1-100)")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent download workers")
    parser.add_argument("--force", action="store_true", help="Re-download and re-encode existing WebP files")
    args = parser.parse_args(argv)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    encoder_name = "Pillow" if Image is not None else (shutil.which("cwebp") or shutil.which("ffmpeg") or "none")
    print(f"Fetching {len(EDITORIAL_ART_MANIFEST)} official Sugimori artworks -> {args.out_dir} (encoder={encoder_name})")

    results: list[tuple[str, int, bool]] = []
    errors: list[tuple[str, Exception]] = []

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        future_map = {
            pool.submit(fetch_one, slug, art_id, args.out_dir, args.max_dim, args.quality, args.force): slug
            for slug, art_id in EDITORIAL_ART_MANIFEST
        }
        for future in as_completed(future_map):
            slug = future_map[future]
            try:
                results.append(future.result())
            except Exception as exc:
                errors.append((slug, exc))

    if errors:
        for slug, exc in sorted(errors):
            print(f"ERROR {slug}: {exc}", file=sys.stderr)
        return 1

    results.sort(key=lambda item: item[0])
    total_bytes = sum(size for _, size, _ in results)
    fetched_count = sum(1 for _, _, fetched in results if fetched)

    for slug, size, fetched in results:
        status = "saved" if fetched else "cached"
        print(f"  [{status}] {slug}.webp ({size / 1024:.1f} KB)")

    print(
        f"Done: {len(results)} files ({fetched_count} newly fetched), "
        f"total {total_bytes / 1024:.1f} KB ({total_bytes / (1024 * 1024):.2f} MB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
