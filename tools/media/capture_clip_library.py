#!/usr/bin/env python3
"""Reproducible Clip & Screenshot Library Builder for Boundless Black 2 (Base, Vol. I, Vol. II, Unwritten, New 3DS).

Synthesizes realistic, badge-cap-accurate saves with canonical protagonists per volume:
  - Base / Vol. I / Vol. II / 3DS: believable progression teams & authentic Nate/Rosa/Hilbert/Hilda models
  - Unwritten: strictly Hilbert in Act I (BW1 Unova) and Rosa in Act II/III (Unova Fracture & Johto) — NEVER Nate

Captures clean base-battle-background footage via hidden, zero-keyboard Azahar 3DS replays
(`tools/port/replay_harness.py`) and outputs:
  - Web-ready clips & screenshots in `web/public/media/features/`
  - High-bitrate 60/30 FPS archival trailer masters + QA contact sheets in `build/clip-library/`

Usage:
  .venv/bin/python3 tools/media/capture_clip_library.py --list
  .venv/bin/python3 tools/media/capture_clip_library.py --only media-base-mega-evolution,media-vol2-boss-battle
  .venv/bin/python3 tools/media/capture_clip_library.py --all
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port"), str(ROOT / "tools" / "story")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import replay_harness as rh  # noqa: E402
import save_editor as se  # noqa: E402
import save_factory as sf  # noqa: E402
from tools.story.stage_inspect import encode_clip_raw_to_mp4  # noqa: E402
from tools.unwritten.smoke_unwritten_story import (  # noqa: E402
    BOOT_STEPS,
    STAGE_ACT3_JOHTO,
    UNWRITTEN_ERA_BW1,
    UNWRITTEN_ERA_BW2,
    build_unwritten_story_save,
)

WEB_MEDIA_DIR = ROOT / "web" / "public" / "media" / "features"
CLIP_LIB_DIR = ROOT / "build" / "clip-library"
SAVES_DIR = CLIP_LIB_DIR / "saves"
RUNS_DIR = CLIP_LIB_DIR / "runs"
MASTERS_DIR = CLIP_LIB_DIR / "masters"
SHEETS_DIR = CLIP_LIB_DIR / "sheets"

EVENT_FLAG_CONTINUE_SCRIPT = 0x0965
BB2_ITEM_KEY_STONE = 1001
BB2_WORK_LAST_POKEBALL = 0x5016
BB2_WORK_ALT_STYLE = 0x5002

PROTAGONISTS: dict[str, dict[str, Any]] = {
    "nate": {"name": "Nate", "gender": 0, "alt_style": 0},
    "rosa": {"name": "Rosa", "gender": 1, "alt_style": 0},
    "hilbert": {"name": "Hilbert", "gender": 0, "alt_style": 2},
    "hilda": {"name": "Hilda", "gender": 1, "alt_style": 2},
}


def _encode_gen5_name(name: str, max_chars: int = 8) -> bytes:
    chars = [ord(c) for c in name[: max_chars - 1]] + [0xFFFF]
    chars += [0xFFFF] * (max_chars - len(chars))
    return struct.pack(f"<{max_chars}H", *chars)


def _set_b2dexext_evnt_work(buf: bytearray, work_id: int, value: int) -> None:
    """Write a Boundless extended EventWork (0x5000..0x507F) into every valid B2DEXEXT slot's EVNT TLV."""
    if not (0x5000 <= work_id <= 0x507F):
        raise ValueError(f"work_id 0x{work_id:04X} outside EVNT TLV range 0x5000..0x507F")
    rel_off = 0x80 + (work_id - 0x5000) * 2
    tlv_order = (b"ITEM", b"EVNT", b"FUSN", b"TMHM", b"RGNF", b"RGNV", b"HVAR")
    for slot_base in sf.BB2_DEXEXT_SLOTS:
        if buf[slot_base : slot_base + 8] != sf.BB2_DEXEXT_MAGIC:
            continue
        p_start = slot_base + sf.BB2_DEXEXT_HEADER_SIZE
        psz = struct.unpack_from("<I", buf, slot_base + 0x0C)[0]
        payload = bytearray(buf[p_start : p_start + psz])
        form_cnt = struct.unpack_from("<I", payload, 0x44DC)[0]
        pos = 0x44E0 + form_cnt * 20
        evnt_off: int | None = None
        ins_pos = psz
        while pos + 8 <= len(payload):
            tag = bytes(payload[pos : pos + 4])
            bsz = struct.unpack_from("<H", payload, pos + 6)[0]
            if tag == b"EVNT":
                evnt_off = pos + 8
                break
            if tag in tlv_order and tlv_order.index(tag) > tlv_order.index(b"EVNT"):
                ins_pos = pos
                break
            pos += 8 + bsz
        if evnt_off is None:
            chunk = b"EVNT" + struct.pack("<HH", 1, 0x180) + bytes(0x180)
            payload[ins_pos:ins_pos] = chunk
            evnt_off = ins_pos + 8
            struct.pack_into("<I", buf, slot_base + 0x0C, len(payload))
        struct.pack_into("<H", payload, evnt_off + rel_off, value & 0xFFFF)
        buf[p_start : p_start + len(payload)] = payload


def build_bb2_save(
    out_path: Path,
    *,
    base_save: str = "boundless-route19-starter",
    protagonist: str = "rosa",
    zone: int | None = None,
    pos: tuple[float, float, float] | None = None,
    rotation: int = 0,
    badges: int = 0,
    money: int = 25000,
    clear_party: bool = True,
    add_mons: list[str] | None = None,
    give_items: list[str] | None = None,
    key_stone: bool = False,
    last_pokeball_id: int | None = None,
    instant_ui: bool = True,
    fast_battles: bool = False,
    ow_encounters: bool = True,
    battle_info: bool = True,
    ui_theme: str = "b2",
    color_theme: int | None = None,
    flags: dict[int, int] | None = None,
    evars: dict[int, int] | None = None,
    continue_script_rebuild: bool = True,
) -> Path:
    """Synthesize a CRC + B2DEXEXT SHA-256 verified 1 MiB Boundless Black 2 save."""
    if protagonist not in PROTAGONISTS:
        raise ValueError(f"Unknown protagonist {protagonist!r}")
    p_info = PROTAGONISTS[protagonist]
    idx = se.get_index()
    base_path = sf._resolve_base_save(base_save)
    raw = bytearray(base_path.read_bytes())
    # Stamp canonical protagonist name & gender BEFORE edit_save so synthesized mons inherit the real OT (never "AAAAAAA")
    encoded_name = _encode_gen5_name(p_info["name"], 8)
    for bank_base in (sf.BB2_MAIN_OFFSET, sf.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", raw, bank_base + sf.BB2_FOOTER_OFFSET)
        if tsz != sf.BB2_TOTAL_SIZE or mag != sf.BB2_MAGIC:
            continue
        t_off = bank_base + sf.BB2_BLOCKS[sf.BLK_TRAINER][0]
        raw[t_off + 0x04 : t_off + 0x14] = encoded_name
        raw[t_off + 0x20] = 8 if p_info["gender"] == 1 else 0
        raw[t_off + 0x21] = p_info["gender"] & 1
    raw = bytes(raw)

    parsed_mons = [se.parse_mon_spec(m, idx) for m in (add_mons or [])]
    parsed_items = [se.parse_give_item_spec(it, idx) for it in (give_items or [])]

    all_flags = dict(flags or {})
    if continue_script_rebuild and zone is not None:
        all_flags.setdefault(EVENT_FLAG_CONTINUE_SCRIPT, 1)

    f_cond: dict[str, Any] = {
        "badges": badges,
        "money": money,
        "text_speed": "fast",
        "instant_ui": instant_ui,
        "fast_battles": fast_battles,
        "3d_backdrops": False,
        "battle_info": battle_info,
        "ow_encounters": ow_encounters,
        "ui_theme": ui_theme,
        "cgear": False,
        "flags": all_flags,
        "vars": dict(evars or {}),
    }
    if color_theme is not None:
        f_cond["color_theme"] = color_theme
    if key_stone:
        f_cond.setdefault("items", []).append(f"key_items:{BB2_ITEM_KEY_STONE}:1")

    edited, _ = se.edit_save(
        raw,
        zone=zone,
        pos=pos,
        clear_party=clear_party,
        add_mons=parsed_mons,
        give_items=parsed_items,
        factory_conditions=f_cond,
    )
    buf = bytearray(edited)

    # Set trainer identity, world_y, and spawn_info cleanly across valid banks
    encoded_name = _encode_gen5_name(p_info["name"], 8)
    for bank_base in (sf.BB2_MAIN_OFFSET, sf.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", buf, bank_base + sf.BB2_FOOTER_OFFSET)
        if tsz != sf.BB2_TOTAL_SIZE or mag != sf.BB2_MAGIC:
            continue
        t_off = bank_base + sf.BB2_BLOCKS[sf.BLK_TRAINER][0]
        buf[t_off + 0x04 : t_off + 0x14] = encoded_name
        buf[t_off + 0x20] = 8 if p_info["gender"] == 1 else 0
        buf[t_off + 0x21] = p_info["gender"] & 1

        if zone is not None and pos is not None:
            x_fx = sf._coordinate_fx32(pos[0])
            y_fx = int(round(pos[1] * 65536))
            z_fx = sf._coordinate_fx32(pos[2])
            spawn_info = struct.pack(
                "<IhhhHIiii",
                1,
                int(zone),
                -1,
                int(rotation),
                0,
                0,
                x_fx,
                y_fx,
                z_fx,
            )
            p_off = bank_base + sf.BB2_BLOCKS[sf.BLK_PLAYER][0]
            buf[p_off + 0x00 : p_off + 0x1C] = spawn_info
            buf[p_off + 0x38 : p_off + 0x54] = spawn_info
            struct.pack_into("<H", buf, p_off + 0x76, int(zone) & 0xFFFF)
            loc_off = p_off + 0x80
            struct.pack_into("<iii", buf, loc_off + 4, x_fx, y_fx, z_fx)
            struct.pack_into("<h", buf, loc_off + 20, int(rotation))

    # Set BW1 protagonist skin (`0x5002`) and optional pre-armed Quick Throw Poké Ball (`0x5016`)
    _set_b2dexext_evnt_work(buf, BB2_WORK_ALT_STYLE, p_info["alt_style"])
    if last_pokeball_id is not None:
        _set_b2dexext_evnt_work(buf, BB2_WORK_LAST_POKEBALL, last_pokeball_id)

    sf._reseal_boundless_1m(buf)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(buf))
    return out_path


def composite_dual_pip(top_path: Path, bot_path: Path, out_path: Path, *, pip_scale: float = 1.0) -> Path:
    """Composite crisp 2x 800x480 top screen + bottom touchscreen PiP in lower-right corner."""
    top = Image.open(top_path).convert("RGB").resize((800, 480), Image.Resampling.NEAREST)
    bot = Image.open(bot_path).convert("RGB")
    bw = int(round(320 * pip_scale))
    bh = int(round(240 * pip_scale))
    bot_r = bot.resize((bw, bh), Image.Resampling.NEAREST)

    # Omit bottom PiP when the bottom screen is black or just the idle dark Poké Ball standby screen.
    small = bot_r.resize((32, 24))
    sample = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    bright_frac = sum(1 for r, g, b in sample if (r + g + b) > 220) / len(sample)
    avg_luma = sum(r + g + b for r, g, b in sample) / (len(sample) * 3)
    if avg_luma >= 28.0 and bright_frac >= 0.08:
        margin = 14
        x0 = 800 - bw - margin
        y0 = 480 - bh - margin
        draw = ImageDraw.Draw(top)
        # Subtle outer shadow + crisp border
        draw.rectangle((x0 - 3, y0 - 3, x0 + bw + 3, y0 + bh + 3), fill=(10, 12, 16))
        draw.rectangle((x0 - 2, y0 - 2, x0 + bw + 2, y0 + bh + 2), outline=(225, 232, 240), width=2)
        top.paste(bot_r, (x0, y0))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() == ".webp":
        top.save(out_path, format="WEBP", quality=92, method=6)
    else:
        top.save(out_path)
    return out_path


def save_single_webp(top_path: Path, out_path: Path) -> Path:
    top = Image.open(top_path).convert("RGB").resize((800, 480), Image.Resampling.NEAREST)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    top.save(out_path, format="WEBP", quality=92, method=6)
    return out_path


def encode_dual_pip_mp4(
    shots: list[dict[str, Any]],
    out_web_mp4: Path,
    out_master_mp4: Path,
    sheet_path: Path,
    *,
    fps: float = 20.0,
    pip_scale: float = 1.0,
    always_pip: bool = False,
) -> dict[str, Any]:
    """Composite a sorted shot_range sequence into a crisp dual-screen PiP MP4 + archival master + QA sheet."""
    seq_dir = out_master_mp4.parent / f"_seq_{out_web_mp4.stem}"
    if seq_dir.exists():
        shutil.rmtree(seq_dir)
    seq_dir.mkdir(parents=True, exist_ok=True)

    composed: list[Path] = []
    for i, s in enumerate(shots):
        top_p = Path(s["top"])
        bot_p = Path(s["bottom"])
        dst = seq_dir / f"frame_{i:04d}.png"
        if always_pip:
            top = Image.open(top_p).convert("RGB").resize((800, 480), Image.Resampling.NEAREST)
            bw, bh = int(round(320 * pip_scale)), int(round(240 * pip_scale))
            bot_r = Image.open(bot_p).convert("RGB").resize((bw, bh), Image.Resampling.NEAREST)
            margin = 14
            x0, y0 = 800 - bw - margin, 480 - bh - margin
            draw = ImageDraw.Draw(top)
            draw.rectangle((x0 - 3, y0 - 3, x0 + bw + 3, y0 + bh + 3), fill=(10, 12, 16))
            draw.rectangle((x0 - 2, y0 - 2, x0 + bw + 2, y0 + bh + 2), outline=(225, 232, 240), width=2)
            top.paste(bot_r, (x0, y0))
            top.save(dst)
        else:
            composite_dual_pip(top_p, bot_p, dst, pip_scale=pip_scale)
        composed.append(dst)

    out_web_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_master_mp4.parent.mkdir(parents=True, exist_ok=True)
    sheet_path.parent.mkdir(parents=True, exist_ok=True)

    # Web MP4 (800x480 crisp)
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", f"{fps:.4f}",
            "-i", str(seq_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-crf", "19", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_web_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # High-bitrate 1600x960 trailer master
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", f"{fps:.4f}",
            "-i", str(seq_dir / "frame_%04d.png"),
            "-vf", "scale=1600:960:flags=neighbor,format=yuv420p",
            "-c:v", "libx264", "-crf", "14", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_master_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # 12-tile QA contact sheet
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_web_mp4),
            "-vf", f"fps={max(0.5, 12.0 / max(1.0, len(composed) / fps)):.3f},scale=400:-1,tile=4x3",
            "-frames:v", "1", str(sheet_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(seq_dir, ignore_errors=True)
    return {
        "frames": len(composed),
        "fps": fps,
        "duration_sec": round(len(composed) / fps, 2),
        "web": str(out_web_mp4),
        "master": str(out_master_mp4),
        "sheet": str(sheet_path),
    }


def encode_top_video_mp4(
    clip_raw: Path,
    out_web_mp4: Path,
    out_master_mp4: Path,
    sheet_path: Path,
) -> dict[str, Any]:
    """Encode a 60 FPS PBWV top-screen stream into both web 800x480 MP4 and 1600x960 trailer master."""
    out_web_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_master_mp4.parent.mkdir(parents=True, exist_ok=True)
    sheet_path.parent.mkdir(parents=True, exist_ok=True)

    meta = encode_clip_raw_to_mp4(
        clip_raw,
        out_web_mp4,
        sheet_out=sheet_path,
        sheet_samples=16,
        cols=4,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_web_mp4),
            "-vf", "scale=1600:960:flags=neighbor,format=yuv420p",
            "-c:v", "libx264", "-crf", "14", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_master_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    meta["web"] = str(out_web_mp4)
    meta["master"] = str(out_master_mp4)
    return meta


def _run_3ds(
    slug: str,
    save_path: Path,
    steps: list[dict[str, Any]],
    *,
    target: str = "boundless-b2-debug",
    options_text: str | None = None,
    crop: str = "both",
    timeout: int = 240,
    boot_steps: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    run_dir = RUNS_DIR / slug
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    lead_boot = list(BOOT_STEPS) if boot_steps is None else list(boot_steps)
    scen: dict[str, Any] = {
        "save": str(save_path),
        "target": target,
        "steps": lead_boot + steps + [{"shot_done": True}],
        "crop": crop,
        "sheet": False,
        "timeout": timeout,
        "assert": {"no_fatal": True},
    }
    if options_text:
        scen["options_text"] = options_text
    rep = rh.run_script_scenario(
        slug,
        scen,
        save_override=str(save_path),
        target_override=target,
        out_dir=run_dir,
        window_mode="hidden",
    )
    if rep.get("result") != "pass":
        raise RuntimeError(f"Replay {slug} failed: {rep.get('failures')}")
    return rep


# ============================================================================
# Shot Definitions (Volume-accurate, realistic teams & protagonists)
# ============================================================================

def shot_base_mega_evolution() -> dict[str, Any]:
    """Base: Champion Iris (Lv 60-63) vs Rosa's Lv 62 League team triggering Mega Lucario on base Champion arena."""
    sav = build_bb2_save(
        SAVES_DIR / "base_mega_iris.sav",
        protagonist="rosa",
        zone=144,
        pos=(16.5, 15.0, 35.5),
        rotation=0,
        badges=8,
        money=320000,
        key_stone=True,
        add_mons=[
            "Lucario:lv=62:moves=Aura Sphere,Flash Cannon,Vacuum Wave,Nasty Plot:item=Lucarionite:nature=Timid:ivs=31",
            "Volcarona:lv=62:moves=Fiery Dance,Bug Buzz,Giga Drain,Quiver Dance:item=Leftovers:nature=Timid:ivs=31",
            "Garchomp:lv=62:moves=Earthquake,Dragon Claw,Stone Edge,Swords Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Starmie:lv=62:moves=Surf,Ice Beam,Thunderbolt,Psychic:item=Expert Belt:nature=Timid:ivs=31",
            "Magnezone:lv=62:moves=Thunderbolt,Flash Cannon,Volt Switch,Protect:item=Air Balloon:nature=Modest:ivs=31",
            "Ferrothorn:lv=62:moves=Power Whip,Gyro Ball,Leech Seed,Stealth Rock:item=Rocky Helmet:nature=Relaxed:ivs=31",
        ],
        give_items=["Ultra Ball:20", "Full Restore:10"],
        instant_ui=False,
        fast_battles=False,
    )
    # Talk to Champion Iris -> fast-skip pre-battle dialogue & long Champion intro with ZL+B -> wait 1x -> FIGHT -> MEGA -> Aura Sphere!
    steps = [
        {"tap": "A", "frames": 6, "gap": 24, "zl": True},
        {"tap": "B", "frames": 6, "gap": 24, "repeat": 74, "zl": True},
        {"wait": 45, "zl": False},
        {
            "shot_range": {"step": 3, "prefix": "mega"},
            "actions": [
                {"wait": 15},
                {"touch": [128, 96], "frames": 8, "gap": 36},
                {"touch": [40, 168], "frames": 8, "gap": 32},
                {"touch": [64, 56], "frames": 8, "gap": 340},
            ],
        },
    ]
    rep = _run_3ds("media-base-mega-evolution", sav, steps)
    seq = [s for s in rep["shots"] if s["label"].startswith("mega_")]
    return encode_dual_pip_mp4(
        seq,
        WEB_MEDIA_DIR / "media-base-mega-evolution.mp4",
        MASTERS_DIR / "base_mega_evolution_iris.mp4",
        SHEETS_DIR / "media-base-mega-evolution.png",
        fps=20.0,
    )


def shot_base_johto_overworld() -> dict[str, Any]:
    """Base: Post-League Rosa walking in Ecruteak City (Johto) with Espeon follower active."""
    sav = build_bb2_save(
        SAVES_DIR / "base_johto_ecruteak.sav",
        protagonist="rosa",
        zone=1044,
        pos=(77.5, 0.0, 90.5),
        rotation=0,
        badges=8,
        money=410000,
        add_mons=[
            "Espeon:lv=66:moves=Psychic,Dazzling Gleam,Shadow Ball,Morning Sun:item=Leftovers:nature=Timid:ivs=31",
            "Typhlosion:lv=66:moves=Flamethrower,Earth Power,Focus Blast,Eruption:item=Charcoal:nature=Timid:ivs=31",
            "Feraligatr:lv=66:moves=Waterfall,Crunch,Ice Punch,Dragon Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Ampharos:lv=66:moves=Thunderbolt,Dragon Pulse,Power Gem,Volt Switch:item=Expert Belt:nature=Modest:ivs=31",
        ],
    )
    steps = [
        {"hold": "LEFT", "frames": 36},
        {"wait": 16},
        {"shot": "ecruteak"},
    ]
    rep = _run_3ds("media-base-johto-overworld", sav, steps, crop="top")
    top = Path(next(s["top"] for s in rep["shots"] if s["label"] == "ecruteak"))
    out = save_single_webp(top, WEB_MEDIA_DIR / "media-base-johto-overworld.webp")
    shutil.copy2(top, SHEETS_DIR / "media-base-johto-overworld.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-base-johto-overworld.png")}


def shot_vol1_battle_info() -> dict[str, Any]:
    """Vol. I: Castelia Sewers Double Battle at realistic Lv 19-20 cap (Rosa) showing Battle Info HUD."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_battle_info.sav",
        base_save="boundless-castelia-double",
        protagonist="rosa",
        badges=2,
        money=32000,
        clear_party=True,
        add_mons=[
            "Dewott:lv=20:moves=Razor Shell,Water Pulse,Revenge,Focus Energy:item=Mystic Water:nature=Rash:ivs=28",
            "Growlithe:lv=19:moves=Flame Wheel,Bite,Reversal,Helping Hand:item=Charcoal:nature=Adamant:ivs=28",
            "Magnemite:lv=19:moves=Thunder Shock,Mirror Shot,Thunder Wave,Supersonic:nature=Modest:ivs=28",
            "Arbok:lv=20:moves=Poison Fang,Bite,Glare,Acid Spray:nature=Adamant:ivs=28",
        ],
        give_items=["Great Ball:15", "Super Potion:10"],
        continue_script_rebuild=False,
    )
    steps = [
        {"hold": "UP", "frames": 90, "zl": True},
        {"tap": "A", "frames": 8, "gap": 34, "repeat": 32, "zl": True},
        {"tap": "B", "frames": 8, "gap": 34, "repeat": 74, "zl": True},
        {"wait": 45, "zl": False},
        {"touch": [128, 96], "frames": 8, "gap": 48, "zl": False},
        {"shot": "battle_info"},
    ]
    rep = _run_3ds("media-vol1-battle-info", sav, steps, boot_steps=[{"boot": "cgear_no"}])
    s = next(x for x in rep["shots"] if x["label"] == "battle_info")
    out = composite_dual_pip(Path(s["top"]), Path(s["bottom"]), WEB_MEDIA_DIR / "media-vol1-battle-info.webp")
    composite_dual_pip(Path(s["top"]), Path(s["bottom"]), SHEETS_DIR / "media-vol1-battle-info.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-vol1-battle-info.png")}


def shot_vol1_battle_scan() -> dict[str, Any]:
    """Vol. I: Castelia Gym Leader Burgh (Lv 22-25) vs Hilbert Lv 24 cap team holding L for Battle Scan."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_battle_scan.sav",
        protagonist="hilbert",
        zone=488,
        pos=(15.5, 0.0, 11.5),
        rotation=0,
        badges=2,
        money=44000,
        add_mons=[
            "Pignite:lv=24:moves=Flame Charge,Arm Thrust,Rollout,Defense Curl:item=Berry Juice:nature=Adamant:ivs=28",
            "Arbok:lv=24:moves=Poison Fang,Bite,Glare,Stockpile:item=Black Sludge:nature=Jolly:ivs=28",
            "Magnemite:lv=23:moves=Electro Ball,Mirror Shot,Thunder Wave,Sonic Boom:item=Eviolite:nature=Modest:ivs=28",
            "Growlithe:lv=24:moves=Flame Wheel,Bite,Flame Burst,Helping Hand:item=Charcoal:nature=Adamant:ivs=28",
        ],
        give_items=["Great Ball:15", "Super Potion:10"],
    )
    # Talk to Burgh -> ZL+B through intro -> wait 1x -> hold L while tapping POKéMON [216, 166] -> Battle Scan enemy Party -> A (Ribombee) -> touch SUMMARY [60, 172]!
    steps = [
        {"tap": "A", "frames": 6, "gap": 24, "zl": True},
        {"tap": "B", "frames": 6, "gap": 24, "repeat": 58, "zl": True},
        {"wait": 45, "zl": False},
        {"hold": "L", "frames": 8},
        {"hold": ["L", "T216_166"], "frames": 10},
        {"hold": "L", "frames": 65},
        {"shot": "battle_scan_party"},
        {"tap": "A", "frames": 6, "gap": 32},
        {"touch": [60, 172], "frames": 8, "gap": 75},
        {"shot": "battle_scan"},
    ]
    rep = _run_3ds("media-vol1-battle-scan", sav, steps)
    s = next(x for x in rep["shots"] if x["label"] == "battle_scan")
    sp = next(x for x in rep["shots"] if x["label"] == "battle_scan_party")
    out = composite_dual_pip(Path(s["top"]), Path(s["bottom"]), WEB_MEDIA_DIR / "media-vol1-battle-scan.webp")
    composite_dual_pip(Path(s["top"]), Path(s["bottom"]), SHEETS_DIR / "media-vol1-battle-scan.png")
    composite_dual_pip(Path(sp["top"]), Path(sp["bottom"]), SHEETS_DIR / "media-vol1-battle-scan-party.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-vol1-battle-scan.png")}


def shot_vol1_quick_throw() -> dict[str, Any]:
    """Vol. I: Wild battle in Virbank Complex tall grass (Hilda, Lv 15 team) on base battle BG pressing X Quick Throw."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_quick_throw.sav",
        protagonist="hilda",
        zone=457,
        pos=(24.5, 0.0, 45.5),
        rotation=1,
        badges=1,
        money=18500,
        last_pokeball_id=3,  # Great Ball pre-armed
        add_mons=[
            "Servine:lv=15:moves=Vine Whip,Leaf Tornado,Wrap,Growth:item=Miracle Seed:nature=Timid:ivs=26",
            "Riolu:lv=15:moves=Force Palm,Quick Attack,Counter,Feint:nature=Jolly:ivs=26",
            "Mareep:lv=14:moves=Thunder Shock,Thunder Wave,Cotton Spore,Tackle:nature=Modest:ivs=26",
        ],
        give_items=["Great Ball:20", "Poké Ball:20", "Super Potion:10"],
        ow_encounters=False,  # Classic grass encounter step to guarantee wild battle cleanly
        instant_ui=False,
    )
    # Walk back and forth inside Virbank Complex south tall grass (24,45 — trainer-free!) with ZL until wild battle triggers, clear intro with ZL+B, then 1x press X!
    steps = [
        {"repeat": 18, "actions": [{"hold": "LEFT", "frames": 16, "zl": True}, {"hold": "RIGHT", "frames": 16, "zl": True}]},
        {"tap": "B", "frames": 6, "gap": 24, "repeat": 36, "zl": True},
        {"wait": 45, "zl": False},
        {
            "shot_range": {"step": 3, "prefix": "qthrow"},
            "actions": [
                {"wait": 24},
                {"tap": "X", "frames": 8, "gap": 260},
            ],
        },
    ]
    rep = _run_3ds("media-vol1-quick-throw", sav, steps)
    seq = [s for s in rep["shots"] if s["label"].startswith("qthrow_")]
    return encode_dual_pip_mp4(
        seq,
        WEB_MEDIA_DIR / "media-vol1-quick-throw.mp4",
        MASTERS_DIR / "vol1_quick_throw_virbank.mp4",
        SHEETS_DIR / "media-vol1-quick-throw.png",
        fps=20.0,
    )


def shot_vol1_temperaments() -> dict[str, Any]:
    """Vol. I: Overworld Encounters & Temperaments on open Route 19 tall grass (Hilda, Lv 7 early team + Growlithe follower)."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_temperaments.sav",
        base_save="boundless-route19-starter",
        protagonist="hilda",
        zone=None,
        pos=None,
        badges=0,
        money=4500,
        ow_encounters=True,
        continue_script_rebuild=False,
        add_mons=[
            "Growlithe:lv=7:moves=Bite,Ember,Roar,Leer:nature=Adamant:ivs=26",
            "Oshawott:lv=7:moves=Tackle,Tail Whip,Water Gun:nature=Mild:ivs=26",
        ],
    )
    steps = [
        {"hold": "LEFT", "frames": 36},
        {"wait": 120},
        {
            "shot_video": {"step": 1},
            "actions": [
                {"hold": "LEFT", "frames": 24},
                {"wait": 95},
                {"hold": "RIGHT", "frames": 36},
                {"wait": 100},
                {"hold": "DOWN", "frames": 18},
                {"wait": 100},
                {"hold": "LEFT", "frames": 24},
                {"wait": 95},
            ],
        },
    ]
    rep = _run_3ds("media-vol1-temperaments", sav, steps, crop="top")
    return encode_top_video_mp4(
        Path(rep["clip_raw"]),
        WEB_MEDIA_DIR / "media-vol1-temperaments.mp4",
        MASTERS_DIR / "vol1_temperaments_virbank_60fps.mp4",
        SHEETS_DIR / "media-vol1-temperaments.png",
    )


def shot_vol1_select_menu() -> dict[str, Any]:
    """Vol. I: Extended SELECT Quick Menu in Mistralton City (Hilbert, 5 badges, Lv 42 team + Magnezone follower)."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_select_menu.sav",
        protagonist="hilbert",
        zone=107,
        pos=(75.5, 0.0, 283.5),
        rotation=1,
        badges=5,
        money=180000,
        add_mons=[
            "Magnezone:lv=42:moves=Thunderbolt,Flash Cannon,Volt Switch,Thunder Wave:item=Air Balloon:nature=Modest:ivs=31",
            "Excadrill:lv=42:moves=Earthquake,Rock Slide,Iron Head,Swords Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Starmie:lv=42:moves=Surf,Ice Beam,Psychic,Recover:item=Expert Belt:nature=Timid:ivs=31",
            "Arcanine:lv=42:moves=Flare Blitz,ExtremeSpeed,Crunch,Wild Charge:item=Leftovers:nature=Adamant:ivs=31",
        ],
    )
    steps = [
        {"hold": "LEFT", "frames": 24},
        {"wait": 15},
        {"tap": "SELECT", "frames": 6, "gap": 30},
        {"shot": "select_menu"},
    ]
    rep = _run_3ds("media-vol1-select-menu", sav, steps, crop="top")
    top = Path(next(s["top"] for s in rep["shots"] if s["label"] == "select_menu"))
    out = save_single_webp(top, WEB_MEDIA_DIR / "media-vol1-select-menu.webp")
    shutil.copy2(top, SHEETS_DIR / "media-vol1-select-menu.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-vol1-select-menu.png")}


def shot_vol1_dexnav() -> dict[str, Any]:
    """Vol. I: Native-BW2 DexNav Overworld Radar in Virbank Complex beside tall grass (Rosa, Lv 16 team + Servine follower)."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_dexnav.sav",
        protagonist="rosa",
        zone=457,
        pos=(23.5, 0.0, 43.5),
        rotation=1,
        badges=1,
        money=22000,
        ow_encounters=False,
        add_mons=[
            "Servine:lv=16:moves=Leaf Tornado,Leech Seed,Growth,Wrap:nature=Timid:ivs=28",
            "Growlithe:lv=16:moves=Flame Wheel,Bite,Helping Hand,Reversal:nature=Adamant:ivs=28",
            "Magnemite:lv=16:moves=Thunder Shock,Sonic Boom,Thunder Wave,Metal Sound:nature=Modest:ivs=28",
        ],
    )
    # Place DexNav Key Item (ID 431) in slot 0 of Key Items pocket so it is immediately selected
    raw = bytearray(sav.read_bytes())
    p_off, p_cap = sf.BAG_POCKETS["key_items"]
    for base in (sf.BB2_MAIN_OFFSET, sf.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", raw, base + sf.BB2_FOOTER_OFFSET)
        if tsz == sf.BB2_TOTAL_SIZE and mag == sf.BB2_MAGIC:
            bag_base = base + sf.BB2_BLOCKS[sf.BLK_BAG][0] + p_off
            for i in range(p_cap):
                struct.pack_into("<HH", raw, bag_base + i * 4, 0, 0)
            struct.pack_into("<HH", raw, bag_base, 431, 1)
    sf._reseal_boundless_1m(raw)
    sav.write_bytes(bytes(raw))

    # Open X-Menu -> BAG ([64, 96]) -> wait 90f -> touch KEY ITEMS pocket box [88, 108] directly -> A (DexNav) -> A (Use) -> DexNav Grid -> A (Search) -> CRT Radar!
    steps = [
        {"wait": 24},
        {"tap": "X", "frames": 6, "gap": 32},
        {"touch": [64, 96], "frames": 8, "gap": 90},
        {"touch": [88, 108], "frames": 8, "gap": 36},
        {"tap": "A", "frames": 6, "gap": 32},
        {"tap": "A", "frames": 6, "gap": 100},
        {"shot": "dexnav_grid"},
        {"tap": "A", "frames": 6, "gap": 105},
        {"shot": "dexnav"},
    ]
    rep = _run_3ds("media-vol1-dexnav", sav, steps)
    s = next(x for x in rep["shots"] if x["label"] == "dexnav")
    sg = next(x for x in rep["shots"] if x["label"] == "dexnav_grid")
    out = composite_dual_pip(Path(s["top"]), Path(s["bottom"]), WEB_MEDIA_DIR / "media-vol1-dexnav.webp")
    composite_dual_pip(Path(s["top"]), Path(s["bottom"]), SHEETS_DIR / "media-vol1-dexnav.png")
    composite_dual_pip(Path(sg["top"]), Path(sg["bottom"]), SHEETS_DIR / "media-vol1-dexnav-grid.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-vol1-dexnav.png")}


def shot_vol1_themes() -> dict[str, Any]:
    """Vol. I: Live Options switching Black 2 <-> White 2 UI Theme + cycling Color Theme accents."""
    sav = build_bb2_save(
        SAVES_DIR / "vol1_themes.sav",
        protagonist="nate",
        zone=62,
        pos=(409.5, 0.0, 438.5),
        rotation=1,
        badges=3,
        money=85000,
        add_mons=[
            "Krokorok:lv=30:moves=Dig,Crunch,Rock Tomb,Swagger:item=Expert Belt:nature=Jolly:ivs=31",
            "Lucario:lv=30:moves=Force Palm,Bone Rush,Quick Attack,Swords Dance:item=Life Orb:nature=Adamant:ivs=31",
            "Roselia:lv=30:moves=Giga Drain,Magical Leaf,Toxic Spikes,Synthesis:nature=Modest:ivs=31",
            "Gyarados:lv=30:moves=Aqua Tail,Bite,Ice Fang,Dragon Dance:nature=Jolly:ivs=31",
        ],
    )
    # Open X-Menu -> touch OPTIONS (DS 256x192: [192, 144]) -> scroll down to UI THEME -> toggle RIGHT (W2) -> DOWN to COLOR THEME -> cycle RIGHT x4!
    steps = [
        {"tap": "X", "frames": 6, "gap": 24},
        {"touch": [192, 144], "frames": 8, "gap": 40},
        {"tap": "DOWN", "frames": 4, "gap": 8, "repeat": 8},
        {
            "shot_range": {"step": 3, "prefix": "theme"},
            "actions": [
                {"wait": 18},
                {"tap": "RIGHT", "frames": 6, "gap": 30},  # BLACK 2 -> WHITE 2
                {"tap": "DOWN", "frames": 6, "gap": 18},   # -> COLOR THEME
                {"tap": "RIGHT", "frames": 6, "gap": 24},  # Accent 1
                {"tap": "RIGHT", "frames": 6, "gap": 24},  # Accent 2
                {"tap": "RIGHT", "frames": 6, "gap": 24},  # Accent 3
                {"tap": "RIGHT", "frames": 6, "gap": 24},  # Accent 4
                {"tap": "UP", "frames": 6, "gap": 16},
                {"tap": "LEFT", "frames": 6, "gap": 28},   # WHITE 2 -> BLACK 2
            ],
        },
    ]
    rep = _run_3ds("media-vol1-themes", sav, steps)
    seq = [s for s in rep["shots"] if s["label"].startswith("theme_")]
    return encode_dual_pip_mp4(
        seq,
        WEB_MEDIA_DIR / "media-vol1-themes.mp4",
        MASTERS_DIR / "vol1_themes_options.mp4",
        SHEETS_DIR / "media-vol1-themes.png",
        fps=20.0,
        always_pip=True,
    )


def shot_vol2_boss_and_retypes() -> dict[str, Any]:
    """Vol. II: Castelia Gym Leader Burgh (Cap Lv 24-25) vs Rosa's cap-accurate Vol. II counter team incl. Poison/Dark Arbok."""
    sav = build_bb2_save(
        SAVES_DIR / "vol2_burgh_cap24.sav",
        protagonist="rosa",
        zone=488,
        pos=(15.5, 0.0, 11.5),
        rotation=0,
        badges=2,
        money=46000,
        add_mons=[
            "Arbok:lv=24:moves=Poison Fang,Bite,Glare,Acid Spray:item=Berry Juice:nature=Adamant:ivs=28",
            "Pignite:lv=24:moves=Flame Charge,Arm Thrust,Rollout,Defense Curl:item=Charcoal:nature=Adamant:ivs=28",
            "Growlithe:lv=24:moves=Flame Wheel,Bite,Flame Burst,Helping Hand:item=Expert Belt:nature=Jolly:ivs=28",
            "Magnemite:lv=24:moves=Electro Ball,Mirror Shot,Thunder Wave,Sonic Boom:item=Eviolite:nature=Modest:ivs=28",
        ],
        give_items=["Great Ball:15", "Super Potion:10"],
        instant_ui=False,
        fast_battles=False,
    )
    # Talk to Burgh -> ZL+B through intro -> capture Silk Canopy! + A (focus FIGHT) + A (enter Move Select) + A (focus Poison Fang) + A (launch Poison Fang 2x!)
    steps = [
        {"tap": "A", "frames": 6, "gap": 24, "zl": True},
        {"tap": "B", "frames": 6, "gap": 24, "repeat": 56, "zl": True},
        {"wait": 24, "zl": False},
        {
            "shot_range": {"step": 3, "prefix": "v2boss"},
            "actions": [
                {"wait": 120},
                {"tap": "A", "frames": 6, "gap": 18},
                {"tap": "A", "frames": 6, "gap": 55},
                {"tap": "A", "frames": 6, "gap": 18},
                {"tap": "A", "frames": 6, "gap": 260},
            ],
        },
    ]
    rep = _run_3ds("media-vol2-boss-battle", sav, steps)
    seq = [s for s in rep["shots"] if s["label"].startswith("v2boss_")]
    boss_meta = encode_dual_pip_mp4(
        seq,
        WEB_MEDIA_DIR / "media-vol2-boss-battle.mp4",
        MASTERS_DIR / "vol2_boss_burgh.mp4",
        SHEETS_DIR / "media-vol2-boss-battle.png",
        fps=20.0,
    )

    # Also capture Vol. II Species Retypes screenshot: Arbok's Summary screen clearly showing POISON + DARK dual-type badges!
    retype_steps = [
        {"tap": "X", "frames": 6, "gap": 32},
        {"touch": [64, 52], "frames": 8, "gap": 90},     # POKéMON in X-Menu
        {"tap": "A", "frames": 6, "gap": 32},            # Focus / select Arbok (slot 0)
        {"tap": "A", "frames": 6, "gap": 36},            # Open action menu -> SUMMARY
        {"tap": "A", "frames": 6, "gap": 95},            # Enter Summary (POISON / DARK badges!)
        {"shot": "vol2_retypes"},
    ]
    rep_r = _run_3ds("media-vol2-retypes", sav, retype_steps)
    rs = next(s for s in rep_r["shots"] if s["label"] == "vol2_retypes")
    retype_webp = composite_dual_pip(
        Path(rs["top"]),
        Path(rs["bottom"]),
        WEB_MEDIA_DIR / "media-vol2-retypes.webp",
    )
    composite_dual_pip(
        Path(rs["top"]),
        Path(rs["bottom"]),
        SHEETS_DIR / "media-vol2-retypes.png",
    )
    return {"boss": boss_meta, "retypes": str(retype_webp)}


def shot_unwritten_act1_hilbert() -> dict[str, Any]:
    """Unwritten Act I: Hilbert (NEVER Nate) in BW1 Accumula Town Plaza with Oshawott follower."""
    sav_path = SAVES_DIR / "unwritten_act1_hilbert.sav"
    # Spawn on open cobblestone plaza south of the Team Plasma rally crowd so Hilbert strides freely in BW1 Accumula Town
    build_unwritten_story_save(
        sav_path,
        zone_id=1677,
        tile_x=789.5,
        tile_z=661.5,
        rotation=0,
        campaign_stage=0,
        active_era=UNWRITTEN_ERA_BW1,
        player_gender=0,
        player_name="Hilbert",
        base_save="boundless-route19-starter",
        instant_ui=False,
        text_speed="fast",
    )
    steps = [
        {"wait": 24},
        {
            "shot_video": {"step": 1},
            "actions": [
                {"hold": "UP", "frames": 45},
                {"hold": "LEFT", "frames": 45},
                {"wait": 30},
                {"hold": "DOWN", "frames": 45},
                {"hold": "RIGHT", "frames": 45},
                {"wait": 30},
            ],
        },
    ]
    rep = _run_3ds("media-unwritten-act1-hilbert", sav_path, steps, target="unwritten-debug", crop="top")
    return encode_top_video_mp4(
        Path(rep["clip_raw"]),
        WEB_MEDIA_DIR / "media-unwritten-act1-hilbert.mp4",
        MASTERS_DIR / "unwritten_act1_hilbert_accumula_60fps.mp4",
        SHEETS_DIR / "media-unwritten-act1-hilbert.png",
    )


def shot_unwritten_act3_rosa() -> dict[str, Any]:
    """Unwritten Act III: Rosa (NEVER Nate) exploring Mainland Johto (Ecruteak City) with realistic Act III team."""
    base_johto = build_bb2_save(
        SAVES_DIR / "unwritten_act3_rosa_base.sav",
        protagonist="rosa",
        zone=1044,
        pos=(77.5, 0.0, 89.5),
        rotation=0,
        badges=3,
        money=48000,
        add_mons=[
            "Thwackey:lv=28:moves=Razor Leaf,Knock Off,U-turn,Taunt:item=Miracle Seed:nature=Jolly:ivs=28",
            "Espeon:lv=28:moves=Psybeam,Quick Attack,Swift,Morning Sun:item=TwistedSpoon:nature=Timid:ivs=28",
            "Growlithe:lv=27:moves=Flame Wheel,Crunch,Flame Burst,Helping Hand:item=Charcoal:nature=Adamant:ivs=28",
            "Lanturn:lv=27:moves=Spark,BubbleBeam,Confuse Ray,Signal Beam:item=Mystic Water:nature=Modest:ivs=28",
        ],
    )
    sav_path = SAVES_DIR / "unwritten_act3_rosa.sav"
    build_unwritten_story_save(
        sav_path,
        zone_id=1044,
        tile_x=77.5,
        tile_z=89.5,
        rotation=0,
        campaign_stage=STAGE_ACT3_JOHTO,
        active_era=UNWRITTEN_ERA_BW2,
        player_gender=1,
        player_name="Rosa",
        base_save=str(base_johto),
        instant_ui=False,
        text_speed="fast",
    )
    steps = [
        {"wait": 24},
        {
            "shot_video": {"step": 1},
            "actions": [
                {"hold": ["B", "LEFT"], "frames": 54},
                {"hold": ["B", "DOWN"], "frames": 24},
                {"hold": ["B", "RIGHT"], "frames": 84},
                {"hold": ["B", "UP"], "frames": 24},
                {"hold": ["B", "LEFT"], "frames": 42},
                {"wait": 24},
            ],
        },
    ]
    rep = _run_3ds("media-unwritten-act3-rosa", sav_path, steps, target="unwritten-debug", crop="top")
    return encode_top_video_mp4(
        Path(rep["clip_raw"]),
        WEB_MEDIA_DIR / "media-unwritten-act3-rosa.mp4",
        MASTERS_DIR / "unwritten_act3_rosa_johto_60fps.mp4",
        SHEETS_DIR / "media-unwritten-act3-rosa.png",
    )


def shot_3ds_widescreen() -> dict[str, Any]:
    """New 3DS: Iconic native 400x240 widescreen overworld on Mistralton Airport runway (Rosa + Lucario follower)."""
    sav = build_bb2_save(
        SAVES_DIR / "3ds_widescreen.sav",
        protagonist="rosa",
        zone=107,
        pos=(75.5, 0.0, 283.5),
        rotation=3,
        badges=5,
        money=185000,
        add_mons=[
            "Lucario:lv=42:moves=Aura Sphere,Flash Cannon,Bone Rush,Swords Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Excadrill:lv=42:moves=Earthquake,Rock Slide,Iron Head,Swords Dance:item=Soft Sand:nature=Jolly:ivs=31",
            "Starmie:lv=42:moves=Surf,Ice Beam,Psychic,Recover:item=Expert Belt:nature=Timid:ivs=31",
            "Arcanine:lv=42:moves=Flare Blitz,ExtremeSpeed,Crunch,Wild Charge:item=Leftovers:nature=Adamant:ivs=31",
        ],
    )
    steps = [
        {"hold": "LEFT", "frames": 30},
        {"wait": 16},
        {"shot": "widescreen"},
    ]
    rep = _run_3ds("media-3ds-widescreen", sav, steps, crop="top")
    top = Path(next(s["top"] for s in rep["shots"] if s["label"] == "widescreen"))
    out = save_single_webp(top, WEB_MEDIA_DIR / "media-3ds-widescreen.webp")
    shutil.copy2(top, SHEETS_DIR / "media-3ds-widescreen.png")
    return {"web": str(out), "sheet": str(SHEETS_DIR / "media-3ds-widescreen.png")}


def shot_3ds_60fps() -> dict[str, Any]:
    """New 3DS: 60 FPS Overworld sprint + smooth 60 Hz X-Menu in Nimbasa City (Rosa + Lucario follower)."""
    sav = build_bb2_save(
        SAVES_DIR / "3ds_60fps.sav",
        protagonist="rosa",
        zone=62,
        pos=(409.5, 0.0, 438.5),
        rotation=3,
        badges=3,
        money=85000,
        add_mons=[
            "Lucario:lv=30:moves=Force Palm,Bone Rush,Quick Attack,Swords Dance:item=Life Orb:nature=Adamant:ivs=31",
            "Krokorok:lv=30:moves=Dig,Crunch,Rock Tomb,Swagger:item=Expert Belt:nature=Jolly:ivs=31",
            "Roselia:lv=30:moves=Giga Drain,Magical Leaf,Toxic Spikes,Synthesis:nature=Modest:ivs=31",
            "Gyarados:lv=30:moves=Aqua Tail,Bite,Ice Fang,Dragon Dance:nature=Jolly:ivs=31",
        ],
    )
    steps = [
        {"wait": 20},
        {
            "shot_video": {"step": 1},
            "actions": [
                {"hold": ["B", "RIGHT"], "frames": 60},
                {"hold": ["B", "UP"], "frames": 45},
                {"hold": ["B", "LEFT"], "frames": 60},
                {"tap": "X", "frames": 6, "gap": 55},
                {"tap": "B", "frames": 6, "gap": 35},
            ],
        },
    ]
    rep = _run_3ds("media-3ds-60fps", sav, steps, options_text="fps60 1\nsmooth3d 2\nfps_counter 1\n", crop="top")
    return encode_top_video_mp4(
        Path(rep["clip_raw"]),
        WEB_MEDIA_DIR / "media-3ds-60fps.mp4",
        MASTERS_DIR / "3ds_60fps_nimbasa.mp4",
        SHEETS_DIR / "media-3ds-60fps.png",
    )


def _encode_zl_ff_dedup_mp4(
    clip_raw: Path,
    out_web_mp4: Path,
    out_master_mp4: Path,
    sheet_path: Path,
    *,
    zl_start_frame: int,
    zl_end_frame: int,
) -> dict[str, Any]:
    """Encode a PBWV capture with ZL 4x fast-forward cleanly.

    During ZL fast-forward, PBWV records every skipped simulation tick as a byte-identical
    repeat of the last presented framebuffer (7 duplicates per rendered frame in 60fps mode),
    which makes naive 60fps playback look like 7.5fps lag at 1x speed. Dropping exact-duplicate
    skipped frames inside [zl_start_frame, zl_end_frame) restores the true smooth 4x speed
    seen on real New 3DS hardware.
    """
    raw = clip_raw.read_bytes()
    magic, wh, _step, _start = struct.unpack_from("<4I", raw, 0)
    if magic != 0x56574250:
        raise ValueError(f"Bad PBWV magic 0x{magic:08x} in {clip_raw}")
    w = wh & 0xFFFF
    h = (wh >> 16) & 0xFFFF
    fbytes = w * h * 2
    total = (len(raw) - 16) // fbytes

    kept_frames: list[bytes] = []
    prev_zl: bytes | None = None
    zl_kept = 0
    for i in range(total):
        chunk = raw[16 + i * fbytes : 16 + (i + 1) * fbytes]
        if zl_start_frame <= i < zl_end_frame:
            if prev_zl is not None and chunk == prev_zl:
                continue
            prev_zl = chunk
            # Hold each presented FF frame for 2 display frames at 60fps (= 30fps presentation of 4x-spaced ticks -> crisp ~3.5-4x speed!)
            kept_frames.append(chunk)
            kept_frames.append(chunk)
            zl_kept += 1
        else:
            prev_zl = None
            kept_frames.append(chunk)

    out_web_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_master_mp4.parent.mkdir(parents=True, exist_ok=True)
    sheet_path.parent.mkdir(parents=True, exist_ok=True)

    # Encode 800x480 @ 60fps web MP4
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb565le",
            "-s", f"{w}x{h}", "-r", "60", "-i", "pipe:0",
            "-vf", "scale=800:480:flags=neighbor,format=yuv420p",
            "-c:v", "libx264", "-crf", "16", "-preset", "slow",
            "-movflags", "+faststart", str(out_web_mp4),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    assert proc.stdin is not None
    for chunk in kept_frames:
        proc.stdin.write(chunk)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg web encode failed for ZL FF")

    # 1600x960 trailer master
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_web_mp4),
            "-vf", "scale=1600:960:flags=neighbor,format=yuv420p",
            "-c:v", "libx264", "-crf", "14", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_master_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    dur = max(1.0, len(kept_frames) / 60.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_web_mp4),
            "-vf", f"fps={max(1.0, 16.0 / dur):.3f},scale=400:-1,tile=4x4",
            "-frames:v", "1", str(sheet_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return {
        "raw_frames": total,
        "zl_unique_frames": zl_kept,
        "output_frames": len(kept_frames),
        "fps": 60.0,
        "duration_sec": round(len(kept_frames) / 60.0, 2),
        "web": str(out_web_mp4),
        "master": str(out_master_mp4),
        "sheet": str(sheet_path),
    }


def shot_3ds_zl_ff() -> dict[str, Any]:
    """New 3DS: ZL 4x Fast-Forward along Mistralton City Airport runway (Hilbert + Magnezone): smooth 1x -> blistering 4x FF -> 1x."""
    sav = build_bb2_save(
        SAVES_DIR / "3ds_zl_ff.sav",
        protagonist="hilbert",
        zone=107,
        pos=(71.5, 0.0, 298.5),
        rotation=0,
        badges=5,
        money=180000,
        add_mons=[
            "Magnezone:lv=42:moves=Thunderbolt,Flash Cannon,Volt Switch,Thunder Wave:item=Air Balloon:nature=Modest:ivs=31",
            "Excadrill:lv=42:moves=Earthquake,Rock Slide,Iron Head,Swords Dance:item=Life Orb:nature=Jolly:ivs=31",
            "Starmie:lv=42:moves=Surf,Ice Beam,Psychic,Recover:item=Expert Belt:nature=Timid:ivs=31",
        ],
    )
    # 1x UP 96f (1.6s smooth 60fps) -> ZL 4x zipping full runway UP/DOWN/UP/DOWN (640 sim frames -> ~80 unique presented FF frames = ~2.6s at true 4x!) -> 1x UP 96f (1.6s smooth 60fps)
    steps = [
        {"wait": 20},
        {
            "shot_video": {"step": 1},
            "actions": [
                {"hold": ["B", "UP"], "frames": 96},
                {"hold": ["B", "UP", "ZL"], "frames": 144},
                {"hold": ["B", "DOWN", "ZL"], "frames": 240},
                {"hold": ["B", "UP", "ZL"], "frames": 240},
                {"hold": ["B", "DOWN", "ZL"], "frames": 160},
                {"hold": ["B", "DOWN"], "frames": 96},
            ],
        },
    ]
    rep = _run_3ds("media-3ds-zl-ff", sav, steps, options_text="fps60 1\nsmooth3d 2\n", crop="top")
    return _encode_zl_ff_dedup_mp4(
        Path(rep["clip_raw"]),
        WEB_MEDIA_DIR / "media-3ds-zl-ff.mp4",
        MASTERS_DIR / "3ds_zl_ff_mistralton.mp4",
        SHEETS_DIR / "media-3ds-zl-ff.png",
        zl_start_frame=96,
        zl_end_frame=96 + 144 + 240 + 240 + 160,
    )


def shot_3ds_livesync_pip() -> dict[str, Any]:
    """New 3DS LiveSync gameplay PiP: Hilda's authentic Virbank Lv 15 team catching wild Lv 13 Mudbray via Quick Ball on clean base BG."""
    sav = build_bb2_save(
        SAVES_DIR / "3ds_livesync_before.sav",
        protagonist="hilda",
        zone=457,
        pos=(24.5, 0.0, 45.5),
        rotation=1,
        badges=1,
        money=18500,
        last_pokeball_id=15,  # Quick Ball pre-armed for guaranteed Turn-1 catch!
        add_mons=[
            "Servine:lv=15:moves=Vine Whip,Leaf Tornado,Wrap,Growth:item=Miracle Seed:nature=Timid:ivs=26",
            "Riolu:lv=15:moves=Force Palm,Quick Attack,Counter,Feint:nature=Jolly:ivs=26",
            "Mareep:lv=14:moves=Thunder Shock,Thunder Wave,Cotton Spore,Tackle:nature=Modest:ivs=26",
        ],
        give_items=["Quick Ball:20", "Great Ball:20", "Super Potion:10"],
        ow_encounters=False,
        instant_ui=True,
        fast_battles=True,
    )
    steps = [
        {"repeat": 18, "actions": [{"hold": "LEFT", "frames": 16, "zl": True}, {"hold": "RIGHT", "frames": 16, "zl": True}]},
        {"tap": "B", "frames": 6, "gap": 24, "repeat": 36, "zl": True},
        {"wait": 45, "zl": False},
        {
            "shot_range": {"step": 3, "prefix": "lsync"},
            "actions": [
                {"wait": 24},
                {"tap": "X", "frames": 8, "gap": 390},
            ],
        },
    ]
    rep = _run_3ds("media-3ds-livesync-pip", sav, steps)
    seq = [s for s in rep["shots"] if s["label"].startswith("lsync_")]
    return encode_dual_pip_mp4(
        seq,
        CLIP_LIB_DIR / "masters" / "_livesync_pip_web.mp4",
        MASTERS_DIR / "3ds_livesync_pip_virbank.mp4",
        SHEETS_DIR / "media-3ds-livesync-pip.png",
        fps=20.0,
    )


SHOTS: dict[str, Any] = {
    "media-base-mega-evolution": shot_base_mega_evolution,
    "media-base-johto-overworld": shot_base_johto_overworld,
    "media-vol1-battle-info": shot_vol1_battle_info,
    "media-vol1-battle-scan": shot_vol1_battle_scan,
    "media-vol1-quick-throw": shot_vol1_quick_throw,
    "media-vol1-temperaments": shot_vol1_temperaments,
    "media-vol1-select-menu": shot_vol1_select_menu,
    "media-vol1-dexnav": shot_vol1_dexnav,
    "media-vol1-themes": shot_vol1_themes,
    "media-vol2-boss-and-retypes": shot_vol2_boss_and_retypes,
    "media-unwritten-act1-hilbert": shot_unwritten_act1_hilbert,
    "media-unwritten-act3-rosa": shot_unwritten_act3_rosa,
    "media-3ds-widescreen": shot_3ds_widescreen,
    "media-3ds-60fps": shot_3ds_60fps,
    "media-3ds-zl-ff": shot_3ds_zl_ff,
    "media-3ds-livesync-pip": shot_3ds_livesync_pip,
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Capture authentic, volume-accurate Boundless Black 2 clip library.")
    ap.add_argument("--list", action="store_true", help="List available shot slugs and exit")
    ap.add_argument("--only", type=str, default="", help="Comma-separated shot slugs to run")
    ap.add_argument("--all", action="store_true", help="Run all shots")
    args = ap.parse_args()

    if args.list or (not args.only and not args.all):
        for k, fn in SHOTS.items():
            print(f"  {k:30s} - {(fn.__doc__ or '').strip()}")
        return 0

    selected = list(SHOTS.keys()) if args.all else [s.strip() for s in args.only.split(",") if s.strip()]
    for s in selected:
        if s not in SHOTS:
            print(f"Unknown shot: {s}", file=sys.stderr)
            return 2

    results: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for slug in selected:
        print(f"\n=== Capturing {slug} ===", flush=True)
        try:
            res = SHOTS[slug]()
            results[slug] = res
            print(f"OK {slug}: {json.dumps(res)}", flush=True)
        except Exception as exc:
            errors[slug] = str(exc)
            print(f"FAIL {slug}: {exc}", file=sys.stderr, flush=True)

    manifest = CLIP_LIB_DIR / "manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"results": results, "errors": errors}, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote manifest: {manifest} ({len(results)} ok, {len(errors)} failed)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
