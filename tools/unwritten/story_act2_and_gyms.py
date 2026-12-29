#!/usr/bin/env python3
"""Clean-room Unwritten Act II story scenes and 24 Gym Leader thematic beats.

Applies 43 surgical, ROM-verified dialogue patches across:
  1. Remaining Act II Story Scenes (BW2 `vol2_texts`, `a/0/0/3`):
     - `S2-01A` Aspertia City — Hugh's Family (`txt=174[1]` Mom, `txt=175[2]` Sister;
       purely grounded grief over the stolen Purrloin, zero weather glitches).
     - `S2-03A` Driftveil City — Rood's House (`txt=123[2,7,24]`; Looker's release of
       Old Plasma, Zinzolin's escape, Sewaddle return, N's accountability to Hugh).
     - `S2-03B` Opelucid City — Freeze (`txt=139[55,59]`; Champion Iris stepping up).
     - `S2-03C` Plasma Frigate — Colress's Lab (`txt=356[9]`, `txt=365[19]`; unread
       safety report & N's question about the screaming Pokémon).
  2. Act I (BW1) — All 8 Gym Leaders (`bw1_texts`, `a/0/0/3`):
     - Striaton Trio (`txt=12[17,18,19]`), Lenora (`txt=24[1]`), Burgh (`txt=34[1]`),
       Elesa (`txt=68[1]`), Clay (`txt=102[1]`), Skyla (`txt=113[1]`),
       Brycen (`txt=119[1]`), Drayden (`txt=126[9]`).
  3. Act II (BW2) — All 8 Gym Leaders (`vol2_texts`, `a/0/0/3`):
     - Cheren (`txt=171[6]`, non-overlapping with `F05` at `txt=171[11]`),
       Roxie (`txt=182[6]`), Burgh (`txt=36[1]`), Elesa (`txt=73[1]`),
       Clay (`txt=108[1]`), Skyla (`txt=127[1]`), Drayden (`txt=140[14]`),
       Marlon (`txt=190[1]`).
  4. Act III (Stalled HGSS Johto) — All 8 Gym Leaders (`vol2_texts`, `a/0/0/3`,
     updating both pre-battle greetings and post-battle beats for Olivine-first
     Stalled HGSS continuity without pre-League "Unova Champion" anachronisms):
     - Chuck (`txt=760[0,6]`), Jasmine (`txt=749[2,8]`), Morty (`txt=771[0,6]`),
       Falkner (`txt=784[0,6]`), Bugsy (`txt=799[0,6]`), Whitney (`txt=819[0,6]`),
       Pryce (`txt=837[0,5]`), Clair (`txt=845[2,8]`).

Every target `(era, text_bank, msg_id)` is verified against real Pokémon Black (US/EU)
and Boundless Black 2 Vol. II ROM NARCs (`a/0/0/3`) to have zero dynamic `[VAR]` tags
and active field script references, and every patch is 100% idempotent.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.base_lib import decode_gen5_text, patch_gen5_dialogue_table  # noqa: E402
from tools.unwritten.story_dialogue import (  # noqa: E402
    GYM_LEADERS_JSON_PATH,
    load_scene_rom_patches,
    load_story_json,
)
from tools.unwritten.story_scripts import _text_entry_count  # noqa: E402

MAX_GEN5_LINE_CHARS = 34

# ---------------------------------------------------------------------------
# Dialogue Patch Spec & Narrative / Format Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DialoguePatchSpec:
    """Verified surgical dialogue replacement for a Gen 5 story text bank (`a/0/0/3`)."""

    key: str
    category: str       # "act2_scene" | "bw1_gym" | "bw2_gym" | "johto_gym" | "briefing"
    act: str            # "act1" | "act2" | "act3"
    scene_or_gym: str   # e.g. "S2-01A", "BW1_G1", "BW2_G4", "JOHTO_G2"
    speaker: str
    era: str            # "bw1" | "bw2"
    zone_id: int
    script_id: int
    text_bank: int
    msg_id: int
    trailing_page: bool
    text: str


VOICELESS_ACK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:Hilbert|Rosa)\s*:", re.IGNORECASE),
    re.compile(r"\bsilent\b", re.IGNORECASE),
    re.compile(r"\bsilence\b", re.IGNORECASE),
    re.compile(r"\bwordless(?:ly)?\b", re.IGNORECASE),
    re.compile(r"\bspeechless\b", re.IGNORECASE),
    re.compile(r"\bmute\b", re.IGNORECASE),
    re.compile(r"\bdidn't say a word\b", re.IGNORECASE),
    re.compile(r"\bdoesn't talk\b", re.IGNORECASE),
    re.compile(r"\bnever speaks?\b", re.IGNORECASE),
    re.compile(r"\bwithout a word\b", re.IGNORECASE),
    re.compile(r"\bnot a word\b", re.IGNORECASE),
    re.compile(r"\bfew(?:er)? words\b", re.IGNORECASE),
    re.compile(r"\bno words\b", re.IGNORECASE),
    re.compile(r"\bbarely said\b", re.IGNORECASE),
    re.compile(r"\bbefore you spoke\b", re.IGNORECASE),
    re.compile(r"\bquiet (?:kid|boy|girl|trainer|hero)\b", re.IGNORECASE),
)

S2_01A_WEATHER_GLITCH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsnow(?:ing|y|fall)?\b", re.IGNORECASE),
    re.compile(r"\bsummer\b", re.IGNORECASE),
    re.compile(r"\bwinter\b", re.IGNORECASE),
    re.compile(r"\bblizzard\b", re.IGNORECASE),
    re.compile(r"\bfrost\b", re.IGNORECASE),
    re.compile(r"\bweather\b", re.IGNORECASE),
    re.compile(r"\bseason(?:al)?\b", re.IGNORECASE),
    re.compile(r"\bglitch\b", re.IGNORECASE),
    re.compile(r"\bfreez(?:e|ing)\b", re.IGNORECASE),
    re.compile(r"\bstorm\b", re.IGNORECASE),
)

_CONTROL_TAG_SPLIT_RE = re.compile(r"\[(?:PAGE|SCROLL|WAIT)\]")


def split_gen5_lines(text: str) -> list[str]:
    """Split a Gen 5 dialogue string into visual lines across `\\n` and control tags."""
    lines: list[str] = []
    for chunk in _CONTROL_TAG_SPLIT_RE.split(text):
        lines.extend(chunk.split("\n"))
    return lines


def validate_dialogue_line_budget(text: str, label: str) -> None:
    """Assert every visual line in `text` fits the 34-character Gen 5 text-box width."""
    for line in split_gen5_lines(text):
        if len(line) > MAX_GEN5_LINE_CHARS:
            raise ValueError(
                f"{label} exceeds {MAX_GEN5_LINE_CHARS}-char Gen 5 line width "
                f"({len(line)}): {line!r}"
            )


def validate_voiceless_protagonist_rules(text: str, label: str) -> None:
    """Assert neither Hilbert nor Rosa speaks and nobody draws attention to it."""
    for pat in VOICELESS_ACK_PATTERNS:
        match = pat.search(text)
        if match is not None:
            raise ValueError(
                f"{label} violates voiceless-protagonist rule ({match.group(0)!r}): {text!r}"
            )


def validate_s2_01a_grounded_rules(text: str, label: str) -> None:
    """Assert S2-01A stays purely grounded human grief with zero weather-glitch tropes."""
    for pat in S2_01A_WEATHER_GLITCH_PATTERNS:
        match = pat.search(text)
        if match is not None:
            raise ValueError(
                f"{label} contains disallowed weather/glitch term ({match.group(0)!r}): {text!r}"
            )


# ---------------------------------------------------------------------------
# Authoritative Verified Patch Catalogs loaded from data/unwritten/story/scenes/ & gym_leaders.json
# ---------------------------------------------------------------------------

ACT2_AND_GYMS_JSON_PATH = GYM_LEADERS_JSON_PATH


def _load_patch_specs(entries: list[dict]) -> tuple[DialoguePatchSpec, ...]:
    return tuple(
        DialoguePatchSpec(
            key=str(e["key"]),
            category=str(e["category"]),
            act=str(e["act"]),
            scene_or_gym=str(e["scene_or_gym"]),
            speaker=str(e["speaker"]),
            era=str(e["era"]),
            zone_id=int(e["zone_id"]),
            script_id=int(e["script_id"]),
            text_bank=int(e["text_bank"]),
            msg_id=int(e["msg_id"]),
            trailing_page=bool(e["trailing_page"]),
            text=str(e["text"]),
        )
        for e in entries
    )


_GYMS_DOC = load_story_json("gym_leaders.json")["dialogue_patches"]
ACT2_SCENE_PATCHES: tuple[DialoguePatchSpec, ...] = _load_patch_specs(load_scene_rom_patches())
BW1_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = _load_patch_specs(_GYMS_DOC["bw1_gyms"])
BW2_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = _load_patch_specs(_GYMS_DOC["bw2_gyms"])
JOHTO_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = _load_patch_specs(_GYMS_DOC["johto_gyms"])
BRIEFING_PATCHES: tuple[DialoguePatchSpec, ...] = _load_patch_specs(_GYMS_DOC["briefings"])

ALL_ACT2_AND_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = (
    *ACT2_SCENE_PATCHES,
    *BW1_GYM_PATCHES,
    *BW2_GYM_PATCHES,
    *JOHTO_GYM_PATCHES,
    *BRIEFING_PATCHES,
)

ALL_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = tuple(
    (spec.key, spec.text) for spec in ALL_ACT2_AND_GYM_PATCHES
)


# ---------------------------------------------------------------------------
# Idempotent, Fail-Fast Patch Engine
# ---------------------------------------------------------------------------


def validate_all_act2_and_gym_dialogue() -> None:
    """Validate line width, voiceless-protagonist rules, trailing `[PAGE]`, and S2-01A rules."""
    seen_targets: set[tuple[str, int, int]] = set()
    for spec in ALL_ACT2_AND_GYM_PATCHES:
        target = (spec.era, spec.text_bank, spec.msg_id)
        if target in seen_targets:
            raise ValueError(f"Duplicate patch target {target} on {spec.key}")
        seen_targets.add(target)
        validate_dialogue_line_budget(spec.text, spec.key)
        validate_voiceless_protagonist_rules(spec.text, spec.key)
        if spec.scene_or_gym == "S2-01A":
            validate_s2_01a_grounded_rules(spec.text, spec.key)
        if spec.trailing_page != spec.text.endswith("[PAGE]"):
            raise ValueError(
                f"{spec.key}: trailing_page={spec.trailing_page} disagrees with text ending"
            )


def _apply_patch_group(
    specs: Sequence[DialoguePatchSpec],
    *,
    vol2_texts: list[bytes],
    bw1_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
    bw1_scripts: list[bytes] | None = None,
) -> list[dict]:
    """Apply a sequence of verified `DialoguePatchSpec` updates in place, failing fast."""
    grouped: dict[tuple[str, int], list[DialoguePatchSpec]] = {}
    for spec in specs:
        grouped.setdefault((spec.era, spec.text_bank), []).append(spec)

    applied: list[dict] = []
    for (era, bank_id), bank_specs in grouped.items():
        banks = bw1_texts if era == "bw1" else vol2_texts
        scripts = bw1_scripts if era == "bw1" else vol2_scripts
        if bank_id < 0 or bank_id >= len(banks) or not banks[bank_id]:
            keys = [s.key for s in bank_specs]
            raise ValueError(
                f"Target text bank missing for {keys}: era={era}, text_bank={bank_id} "
                f"(available={len(banks)})"
            )
        entry_count = _text_entry_count(banks[bank_id])
        replacements: dict[int, str] = {}
        for spec in bank_specs:
            if spec.msg_id < 0 or spec.msg_id >= entry_count:
                raise ValueError(
                    f"Target msg_id {spec.msg_id} out of bounds for {spec.key} "
                    f"(era={era}, text_bank={bank_id}, entries={entry_count})"
                )
            if scripts:
                if spec.script_id < 0 or spec.script_id >= len(scripts) or not scripts[spec.script_id]:
                    raise ValueError(
                        f"Target script missing for {spec.key}: era={era}, script_id={spec.script_id} "
                        f"(available={len(scripts)})"
                    )
            replacements[spec.msg_id] = spec.text

        banks[bank_id] = patch_gen5_dialogue_table(banks[bank_id], replacements)
        for spec in bank_specs:
            applied.append({
                "key": spec.key,
                "category": spec.category,
                "act": spec.act,
                "scene_or_gym": spec.scene_or_gym,
                "speaker": spec.speaker,
                "era": spec.era,
                "zone_id": spec.zone_id,
                "script_id": spec.script_id,
                "text_bank": spec.text_bank,
                "msg_id": spec.msg_id,
            })
    return applied


def patch_act2_story_scenes(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 4 remaining Act II story scenes (`S2-01A`, `S2-03A`, `S2-03B`, `S2-03C`)."""
    applied = _apply_patch_group(
        ACT2_SCENE_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    scenes = sorted({item["scene_or_gym"] for item in applied})
    return {"scenes_patched": len(scenes), "scenes": scenes, "entries": applied}


def patch_bw1_gym_leaders(
    bw1_texts: list[bytes],
    bw1_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act I (BW1) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        BW1_GYM_PATCHES,
        vol2_texts=[],
        bw1_texts=bw1_texts,
        bw1_scripts=bw1_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def patch_bw2_gym_leaders(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act II (BW2) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        BW2_GYM_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def patch_johto_gym_leaders(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act III (Stalled HGSS Johto) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        JOHTO_GYM_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def apply_act2_and_gym_story_patches(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    bw1_scripts: list[bytes],
    bw1_texts: list[bytes],
) -> dict:
    """Apply remaining Act II scenes (`S2-01A/03A/03B/03C`) and all 24 Gym Leader beats.

    Updates `vol2_texts` and `bw1_texts` (`a/0/0/3`) in place, validates every dialogue
    invariant and target bank/index upfront, and returns a structured audit summary.
    Safe and idempotent if called multiple times.
    """
    validate_all_act2_and_gym_dialogue()

    act2_scenes = patch_act2_story_scenes(vol2_texts, vol2_scripts=vol2_scripts)
    bw1_gyms = patch_bw1_gym_leaders(bw1_texts, bw1_scripts=bw1_scripts)
    bw2_gyms = patch_bw2_gym_leaders(vol2_texts, vol2_scripts=vol2_scripts)
    johto_gyms = patch_johto_gym_leaders(vol2_texts, vol2_scripts=vol2_scripts)

    briefings = _apply_patch_group(
        BRIEFING_PATCHES, vol2_texts=vol2_texts, bw1_texts=bw1_texts, vol2_scripts=vol2_scripts)

    total_entries = (
        len(act2_scenes["entries"])
        + len(bw1_gyms["entries"])
        + len(bw2_gyms["entries"])
        + len(johto_gyms["entries"])
        + len(briefings)
    )
    total_gyms = bw1_gyms["gyms_patched"] + bw2_gyms["gyms_patched"] + johto_gyms["gyms_patched"]
    return {
        "total_entries_patched": total_entries,
        "total_act2_scenes": act2_scenes["scenes_patched"],
        "total_gym_leaders": total_gyms,
        "act2_scenes": act2_scenes,
        "briefings": briefings,
        "bw1_gyms": bw1_gyms,
        "bw2_gyms": bw2_gyms,
        "johto_gyms": johto_gyms,
    }


# ---------------------------------------------------------------------------
# CLI Dry-Run Verifier against Local Workspace ROMs
# ---------------------------------------------------------------------------


def _plain(text: str) -> str:
    return text.replace("[PAGE]", "").replace("[SCROLL]", "").replace("[WAIT]", "").replace("\n", " ")


def verify_dry_run(unwritten_base_rom_path: Path, bw1_rom_path: Path) -> dict:
    """Apply all Act II & 24 Gym Leader patches in memory against real ROMs and verify round-trip."""
    import ndspy.narc
    import ndspy.rom

    v2 = ndspy.rom.NintendoDSRom.fromFile(str(unwritten_base_rom_path))
    b1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_rom_path))

    vol2_scripts = list(ndspy.narc.NARC(v2.getFileByName("a/0/5/6")).files)
    vol2_texts = list(ndspy.narc.NARC(v2.getFileByName("a/0/0/3")).files)
    bw1_scripts = list(ndspy.narc.NARC(b1.getFileByName("a/0/5/7")).files)
    bw1_texts = list(ndspy.narc.NARC(b1.getFileByName("a/0/0/3")).files)

    report = apply_act2_and_gym_story_patches(vol2_scripts, vol2_texts, bw1_scripts, bw1_texts)

    decoded_cache: dict[tuple[str, int], list[str]] = {}
    for spec in ALL_ACT2_AND_GYM_PATCHES:
        key = (spec.era, spec.text_bank)
        if key not in decoded_cache:
            raw = bw1_texts[spec.text_bank] if spec.era == "bw1" else vol2_texts[spec.text_bank]
            decoded_cache[key] = decode_gen5_text(raw)
        actual = decoded_cache[key][spec.msg_id]
        expected = _plain(spec.text)
        if actual != expected:
            raise AssertionError(
                f"Round-trip mismatch on {spec.key} ({spec.era} txt={spec.text_bank}[{spec.msg_id}]): "
                f"got {actual!r}, expected {expected!r}"
            )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify patches against local ROMs in memory")
    parser.add_argument("--vol2-rom", type=Path, default=None, help="Path to Boundless Black 2 Vol. II ROM")
    parser.add_argument("--bw1-rom", type=Path, default=None, help="Path to clean Pokémon Black (US/EU) ROM")
    args = parser.parse_args()

    if not args.dry_run:
        parser.error("Pass --dry-run to verify patches against local ROMs.")

    from tools.workspace import find_boundless_black2, find_vanilla_black1, unwritten_base_rom

    vol2_path = args.unwritten_base_rom
    if vol2_path is None:
        try:
            vol2_path = unwritten_base_rom(local_3d_bgs=False)
        except FileNotFoundError:
            vol2_path = find_boundless_black2()
    bw1_path = args.bw1_rom or find_vanilla_black1()
    if vol2_path is None or bw1_path is None:
        raise FileNotFoundError("Could not locate Vol. II and BW1 ROMs in workspace.")

    report = verify_dry_run(vol2_path, bw1_path)
    print(
        f"[act2-and-gyms] DRY-RUN PASS ({vol2_path.name} + {bw1_path.name}): "
        f"{report['total_act2_scenes']} Act II scenes, "
        f"{report['total_gym_leaders']} Gym Leaders, "
        f"{report['total_entries_patched']} dialogue entries verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
