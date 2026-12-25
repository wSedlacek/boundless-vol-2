#!/usr/bin/env python3
"""Character dossier builder, story timeline memory engine, scene ledger, and continuity validator.

Powers the N+2 Storytelling Skill (`Director` + `Narrator` + `N` Character Actors):

  - `list-scenes`:      Show all ordered scenes (by act or segment) with recorded/unrecorded status
  - `scene-brief`:      Produce the Director/Narrator/Cast briefing packet for any scene
  - `dossier`:          Build a time-gated Character Actor seed packet (`--as-of <scene_id>`) with:
                          * identity, voice cadence, motives, relationships, arc state
                          * REAL verbatim canonical dialogue examples pulled from BW1/BW2 ROMs & johto_catalog.sqlite
                          * chronological on-screen AND off-screen history strictly UP TO `--as-of` (zero future spoilers!)
                          * accumulated memories from every earlier recorded scene in `data/vol3/story/scenes/`
  - `record-scene`:     Validate and commit a performed scene JSON into `data/vol3/story/scenes/<id>.json`
                        (enforces voiceless Hilbert/Rosa, black-box narration-only, 34-char Gen 5 line budget,
                        `de-aify-prose` lint, and optional `stage_inspect` path/collision verification)
  - `continuity-check`: Audit the recorded scene ledger from start to finish (or across an act/segment)
  - `export-dialogue`:  Emit Gen 5 34-char formatted Python constants & movement sketch from recorded scenes

Clean-room: git stores only character profiles, timeline metadata, and our original recorded scene JSONs;
canonical verbatim quotes are pulled at runtime from local ROMs / `build/johto_reference/johto_catalog.sqlite`.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.workspace import (  # noqa: E402
    find_boundless_black2,
    find_vanilla_black1,
    resolve_shared_dir,
)

STORY_DATA_DIR = ROOT / "data" / "vol3" / "story"
CHARACTERS_PATH = STORY_DATA_DIR / "characters.json"
TIMELINE_PATH = STORY_DATA_DIR / "timeline.json"
SCENES_DIR = STORY_DATA_DIR / "scenes"

GEN5_MAX_LINE_WIDTH = 34

# Tier-2 AI tells + key prose tics distilled from `.agents/skills/de-aify-prose/SKILL.md`
AI_TELL_WORDS = (
    "delve", "delving", "underscore", "underscores", "underscoring",
    "showcase", "showcasing", "pivotal", "intricate", "meticulous",
    "meticulously", "realm", "tapestry", "testament", "boast", "boasts",
    "garnered", "notably", "comprehensive", "multifaceted", "nuanced",
    "seamless", "seamlessly", "leverage", "leveraging", "foster",
    "fostering", "elevate", "embark", "navigate", "landscape", "palpable",
    "vibrant", "robust", "holistic", "poised", "resonate", "crucial",
    "harness", "paving the way", "at the end of the day", "in today's world",
)

SPEAKER_PREFIX_RE = re.compile(
    r"(?:^|\[PAGE\])\s*(?:Mom|Bianca|N|Colress|Cheren|Ghetsis|Hugh|Eusine|Morty|Clair|Silver|Juniper|Sailor|Sage|Hilbert|Rosa|Slowpoke|\[HILBERT\]'s\s+Mom|\[ROSA\]'s\s+Mom|\[HILBERT\]|\[ROSA\])\s*:"
)
VOICELESS_SPEECH_CLAIM_RE = re.compile(
    r"\b(?:hilbert|rosa)\s+(?:said|spoke|told|explained|asked|answered|whispered|shouted|replied)\b"
    r"|\bbefore you spoke\b"
    r"|\bbarely said a word\b",
    re.IGNORECASE,
)


def load_characters(path: Path = CHARACTERS_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_timeline(path: Path = TIMELINE_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_recorded_scene(scene_id: str, scenes_dir: Path = SCENES_DIR) -> dict[str, Any] | None:
    p = scenes_dir / f"{scene_id}.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _resolve_catalog_db() -> Path | None:
    shared = resolve_shared_dir("build/johto_reference", require_file="johto_catalog.sqlite")
    db = shared / "johto_catalog.sqlite"
    return db if db.is_file() else None


def extract_canonical_samples(
    char_spec: dict[str, Any],
    *,
    max_samples: int = 12,
    bw1_rom: Path | None = None,
    bw2_rom: Path | None = None,
    catalog_db: Path | None = None,
) -> list[dict[str, str]]:
    """Pull real verbatim canonical quotes from BW1/BW2 ROMs and `johto_catalog.sqlite` at runtime."""
    sources = char_spec.get("canonical_dialogue_sources") or []
    if not sources or max_samples <= 0:
        return []

    samples: list[dict[str, str]] = []
    seen_texts: set[str] = set()

    # Lazy ROM bank decoder cache
    rom_text_cache: dict[tuple[str, int], list[str]] = {}

    def _get_rom_bank(era: str, bank_id: int) -> list[str]:
        key = (era, bank_id)
        if key in rom_text_cache:
            return rom_text_cache[key]
        rom_path = bw1_rom if era == "bw1" else bw2_rom
        if rom_path is None:
            rom_path = find_vanilla_black1() if era == "bw1" else find_boundless_black2()
        if rom_path is None or not rom_path.is_file():
            rom_text_cache[key] = []
            return []
        try:
            import ndspy.narc  # type: ignore[import-untyped]
            import ndspy.rom  # type: ignore[import-untyped]
            from research.scripts.ingest_nds_roms import decode_gen5_text

            rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
            narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/3"))
            if 0 <= bank_id < len(narc.files):
                lines = decode_gen5_text(narc.files[bank_id])
                rom_text_cache[key] = lines
                return lines
        except Exception:
            pass
        rom_text_cache[key] = []
        return []

    db_path = catalog_db if catalog_db is not None else _resolve_catalog_db()
    conn: sqlite3.Connection | None = None
    if db_path is not None and db_path.is_file():
        try:
            conn = sqlite3.connect(str(db_path))
        except sqlite3.Error:
            conn = None

    try:
        per_source_cap = max(2, (max_samples + len(sources) - 1) // len(sources))
        for src in sources:
            if len(samples) >= max_samples:
                break
            label = src.get("label", "")
            added_here = 0

            if "era" in src and "bank_id" in src:
                lines = _get_rom_bank(src["era"], int(src["bank_id"]))
                keywords = [k.lower() for k in (src.get("keywords") or [])]
                speaker_tag = f"{char_spec['display_name']}:"
                speaker_matches: list[tuple[int, str]] = []
                fallback_matches: list[tuple[int, str]] = []
                for idx, line in enumerate(lines):
                    clean = " ".join(line.split())
                    if len(clean) < 18 or clean in seen_texts:
                        continue
                    if clean.startswith(speaker_tag):
                        speaker_matches.append((idx, clean))
                    elif not re.match(r"^[A-Z][A-Za-z .]{1,20}:", clean):
                        if not keywords or any(kw in clean.lower() for kw in keywords):
                            fallback_matches.append((idx, clean))
                # Prefer lines explicitly spoken by this character (with keyword matches ranked first)
                speaker_matches.sort(
                    key=lambda pair: (0 if (keywords and any(kw in pair[1].lower() for kw in keywords)) else 1, pair[0])
                )
                for idx, clean in (speaker_matches + fallback_matches):
                    if clean in seen_texts:
                        continue
                    seen_texts.add(clean)
                    samples.append(
                        {
                            "source": f"{src['era']} a/0/0/3[{src['bank_id']}][{idx}] ({label})",
                            "text": clean,
                        }
                    )
                    added_here += 1
                    if added_here >= per_source_cap or len(samples) >= max_samples:
                        break
            elif "catalog_source" in src and conn is not None:
                slug = src["catalog_source"]
                search = src.get("search", "")
                speaker_tag = f"{char_spec['display_name']}:"
                if search:
                    rows = conn.execute(
                        """
                        SELECT d.bank_id, d.entry_id, d.text
                        FROM dialogue d
                        JOIN sources s ON s.id = d.source_id
                        WHERE s.slug = ? AND (d.text LIKE ? OR d.text LIKE ?)
                        ORDER BY CASE WHEN d.text LIKE ? THEN 0 ELSE 1 END, d.bank_id, d.entry_id
                        LIMIT ?
                        """,
                        (slug, f"{speaker_tag}%", f"%{search}%", f"{speaker_tag}%", per_source_cap * 4),
                    ).fetchall()
                    for bank_id, entry_id, text in rows:
                        clean = " ".join((text or "").split())
                        if len(clean) < 18 or clean in seen_texts or "{VAR:" in clean:
                            continue
                        if not clean.startswith(speaker_tag) and re.match(r"^[A-Z][A-Za-z .]{1,20}:", clean):
                            continue
                        seen_texts.add(clean)
                        samples.append(
                            {
                                "source": f"{slug} bank={bank_id}[{entry_id}] ({label})",
                                "text": clean,
                            }
                        )
                        added_here += 1
                        if added_here >= per_source_cap or len(samples) >= max_samples:
                            break
    finally:
        if conn is not None:
            conn.close()

    return samples


def build_character_dossier(
    char_id: str,
    *,
    as_of_scene: str | None = None,
    max_samples: int = 12,
    characters_data: dict[str, Any] | None = None,
    timeline_data: dict[str, Any] | None = None,
    scenes_dir: Path = SCENES_DIR,
    include_rom_samples: bool = True,
) -> dict[str, Any]:
    """Assemble the complete, strictly time-gated character seed packet for a Character Actor subagent."""
    chars_doc = characters_data or load_characters()
    tl_doc = timeline_data or load_timeline()
    chars = chars_doc["characters"]
    key = char_id.lower()
    if key not in chars:
        raise KeyError(f"Unknown character {char_id!r}; available: {', '.join(sorted(chars))}")
    spec = chars[key]

    scenes = sorted(tl_doc["scenes"], key=lambda s: int(s["order"]))
    cutoff_order = None
    target_scene_obj = None
    if as_of_scene:
        for sc in scenes:
            if sc["id"] == as_of_scene:
                cutoff_order = int(sc["order"])
                target_scene_obj = sc
                break
        if cutoff_order is None:
            raise KeyError(f"Unknown scene_id {as_of_scene!r}; available: {', '.join(s['id'] for s in scenes)}")

    # Strictly filter history to scenes BEFORE `as_of_scene` + `offscreen_before` OF `as_of_scene`
    # so the character knows everything up to walking onto stage — and ZERO future spoilers!
    past_onscreen: list[dict[str, Any]] = []
    past_offscreen: list[dict[str, Any]] = []
    recorded_memories: list[dict[str, Any]] = []

    for sc in scenes:
        sc_order = int(sc["order"])
        if cutoff_order is not None and sc_order > cutoff_order:
            break

        # Off-screen actions that occurred leading into this scene (including leading into `as_of_scene`)
        for ev in sc.get("offscreen_before") or []:
            if ev.get("character", "").lower() == key:
                past_offscreen.append(
                    {
                        "before_scene": sc["id"],
                        "act": sc["act"],
                        "event": ev["event"],
                    }
                )

        # On-screen events strictly BEFORE `as_of_scene` (or all if no `as_of_scene`)
        if cutoff_order is not None and sc_order == cutoff_order:
            continue

        if key in [c.lower() for c in (sc.get("cast") or [])]:
            past_onscreen.append(
                {
                    "scene_id": sc["id"],
                    "act": sc["act"],
                    "title": sc["title"],
                    "location": sc["location_name"],
                    "outcomes": sc.get("required_outcomes") or [],
                }
            )

        rec = load_recorded_scene(sc["id"], scenes_dir=scenes_dir)
        if rec is not None:
            # Pull what this character actually said/did + any explicit character_updates recorded in the ledger
            spoken: list[str] = []
            for beat in rec.get("beats") or []:
                if (beat.get("speaker") or "").lower() == key and beat.get("text"):
                    spoken.append(beat["text"])
            upd = (rec.get("character_updates") or {}).get(key)
            if spoken or upd:
                recorded_memories.append(
                    {
                        "scene_id": sc["id"],
                        "title": sc["title"],
                        "lines_spoken": spoken,
                        "update": upd,
                    }
                )

    # Filter arc_by_act strictly to COMPLETED prior acts when `as_of_scene` is set so
    # future events inside the current act are NEVER spoiled (current-act progress comes
    # strictly from `past_onscreen_scenes`, `offscreen_actions_to_date`, and `recorded_scene_memories`).
    act_order = {"act1": 1, "act2": 2, "act3": 3}
    visible_acts = spec.get("arc_by_act") or {}
    if target_scene_obj is not None:
        cur_act_num = act_order.get(target_scene_obj["act"], 3)
        visible_acts = {k: v for k, v in visible_acts.items() if act_order.get(k, 99) < cur_act_num}

    samples = extract_canonical_samples(spec, max_samples=max_samples) if include_rom_samples else []

    return {
        "character_id": spec["id"],
        "display_name": spec["display_name"],
        "obj_id": spec["obj_id"],
        "voiceless": bool(spec["voiceless"]),
        "as_of_scene": as_of_scene,
        "role": spec["role"],
        "appearance_markers": spec.get("appearance_markers") or [],
        "voice_cadence": spec["voice_cadence"],
        "speech_patterns": spec.get("speech_patterns") or [],
        "never_says": spec.get("never_says") or [],
        "core_motives": spec.get("core_motives") or [],
        "flaws_and_blindspots": spec.get("flaws_and_blindspots") or [],
        "physical_habits": spec.get("physical_habits") or [],
        "relationships": spec.get("relationships") or {},
        "arc_so_far": visible_acts,
        "past_onscreen_scenes": past_onscreen,
        "offscreen_actions_to_date": past_offscreen,
        "recorded_scene_memories": recorded_memories,
        "canonical_verbatim_samples": samples,
        "global_rules": chars_doc["global_rules"],
    }


def build_scene_brief(
    scene_id: str,
    *,
    characters_data: dict[str, Any] | None = None,
    timeline_data: dict[str, Any] | None = None,
    scenes_dir: Path = SCENES_DIR,
) -> dict[str, Any]:
    """Assemble the Director + Narrator + Cast briefing packet for a single scene."""
    chars_doc = characters_data or load_characters()
    tl_doc = timeline_data or load_timeline()
    scenes = sorted(tl_doc["scenes"], key=lambda s: int(s["order"]))

    idx = next((i for i, s in enumerate(scenes) if s["id"] == scene_id), None)
    if idx is None:
        raise KeyError(f"Unknown scene_id {scene_id!r}")
    scene = scenes[idx]
    prev_scene = scenes[idx - 1] if idx > 0 else None
    next_scene = scenes[idx + 1] if idx + 1 < len(scenes) else None

    prev_recorded = load_recorded_scene(prev_scene["id"], scenes_dir=scenes_dir) if prev_scene else None
    cur_recorded = load_recorded_scene(scene_id, scenes_dir=scenes_dir)

    cast_info = []
    for cid in scene.get("cast") or []:
        c = chars_doc["characters"].get(cid, {})
        cast_info.append(
            {
                "id": cid,
                "display_name": c.get("display_name", cid),
                "obj_id": c.get("obj_id", 0),
                "voiceless": bool(c.get("voiceless", False)),
                "role": c.get("role", ""),
            }
        )

    return {
        "scene": scene,
        "scene_mode": scene.get("scene_mode", "new"),
        "modification_charter": scene.get("modification_charter"),
        "cast_details": cast_info,
        "agent_count": len(cast_info) + 2,  # Director + Narrator + N Characters
        "previous_scene": {
            "id": prev_scene["id"],
            "title": prev_scene["title"],
            "recorded": prev_recorded is not None,
            "summary": (prev_recorded or {}).get("summary"),
        }
        if prev_scene
        else None,
        "next_scene": {"id": next_scene["id"], "title": next_scene["title"]} if next_scene else None,
        "already_recorded": cur_recorded is not None,
        "global_rules": chars_doc["global_rules"],
    }


VALID_MOD_SCOPES = ("minimal_insertion", "single_line_patch", "hook_only", "targeted_beat")
VALID_EDIT_OPS = ("insert_before", "insert_after", "replace_entry")


def validate_scene_payload(
    scene_id: str,
    payload: dict[str, Any],
    *,
    characters_data: dict[str, Any] | None = None,
    timeline_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a performed scene JSON against all Vol. III narrative, Gen 5, and prose invariants."""
    chars_doc = characters_data or load_characters()
    tl_doc = timeline_data or load_timeline()
    chars = chars_doc["characters"]
    voiceless_ids = {cid for cid, c in chars.items() if c.get("voiceless")}
    scene_meta = next((s for s in tl_doc["scenes"] if s["id"] == scene_id), None)

    errors: list[str] = []
    warnings: list[str] = []

    if scene_meta is None:
        errors.append(f"Unknown scene_id {scene_id!r} (not in timeline.json)")
    if payload.get("scene_id") and payload["scene_id"] != scene_id:
        errors.append(f"Payload scene_id {payload['scene_id']!r} != {scene_id!r}")

    scene_mode = (scene_meta or {}).get("scene_mode", "new")
    charter = (scene_meta or {}).get("modification_charter") or {}

    # Baseline scenes are canonical read-only anchors — never modify without explicit charter upgrade!
    if scene_mode == "baseline":
        beats = payload.get("beats") or []
        if beats or not payload.get("no_changes"):
            errors.append(
                f"BASELINE VIOLATION — {scene_id} is an unchanged canonical baseline scene. "
                "Do not alter existing scripts without first upgrading it to scene_mode='modify' "
                "with an explicit modification_charter and narrative_purpose."
            )
        return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings}

    # Existing-scene modifications MUST state upfront why and how much they change, and obey their budget!
    if scene_mode == "modify":
        mod_plan = payload.get("modification_plan")
        if not isinstance(mod_plan, dict):
            errors.append(
                f"MODIFY SCENE VIOLATION — {scene_id} modifies an existing scene and MUST include a "
                "'modification_plan' object (narrative_purpose, scope, anchor_description, preserved_elements)."
            )
        else:
            if not (mod_plan.get("narrative_purpose") or "").strip():
                errors.append("modification_plan.narrative_purpose must explain WHY the existing scene is modified")
            scope = mod_plan.get("scope", "")
            if scope not in VALID_MOD_SCOPES:
                errors.append(f"modification_plan.scope {scope!r} must be one of {VALID_MOD_SCOPES}")
            if not (mod_plan.get("anchor_description") or "").strip():
                errors.append("modification_plan.anchor_description must name the exact existing anchor line/battle")
            if not mod_plan.get("preserved_elements"):
                errors.append("modification_plan.preserved_elements must list what stays untouched in the existing scene")

    director_plan = payload.get("director_plan")
    if not isinstance(director_plan, dict):
        errors.append("Missing required 'director_plan' object")
    else:
        if not director_plan.get("backdrop_summary"):
            warnings.append("director_plan.backdrop_summary is empty")
        if scene_mode == "new" and not director_plan.get("actors"):
            errors.append("director_plan.actors must list starting coordinates for every actor on stage")

    beats = payload.get("beats")
    if not isinstance(beats, list) or (not beats and not (scene_mode == "modify" and charter.get("change_budget") == "hook_only")):
        errors.append("Missing or empty 'beats' list")
        return {"ok": False, "errors": errors, "warnings": warnings}

    # Enforce strict change budget on existing-scene modifications so edits stay surgical!
    # Mutually exclusive dialogue variants sharing a `branch_group` count as 1 player-seen beat.
    if scene_mode == "modify":
        max_dlg = charter.get("max_new_dialogue_beats")
        if isinstance(max_dlg, int):
            dlg_slots = 0
            seen_branch_groups: set[str] = set()
            for b in beats:
                if b.get("kind") != "dialogue":
                    continue
                bg = b.get("branch_group")
                if bg:
                    if bg not in seen_branch_groups:
                        seen_branch_groups.add(bg)
                        dlg_slots += 1
                else:
                    dlg_slots += 1
            if dlg_slots > max_dlg:
                errors.append(
                    f"CHANGE BUDGET EXCEEDED — {scene_id} allows at most {max_dlg} new/edited dialogue beat(s) "
                    f"(change_budget={charter.get('change_budget')!r}), got {dlg_slots}. Trim to stay surgical."
                )

    the_way_count = 0
    em_dash_count = 0

    for i, beat in enumerate(beats):
        kind = beat.get("kind", "")
        speaker = (beat.get("speaker") or "").lower()
        text = beat.get("text") or ""

        if kind not in ("narration", "dialogue", "move", "emote", "choice", "action"):
            errors.append(f"Beat[{i}]: invalid kind {kind!r}")
            continue

        if scene_mode == "modify" and "edit_op" in beat:
            if beat["edit_op"] not in VALID_EDIT_OPS:
                errors.append(f"Beat[{i}]: invalid edit_op {beat['edit_op']!r}; expected {VALID_EDIT_OPS}")
            if beat["edit_op"] in ("insert_before", "insert_after", "replace_entry") and "target_msg_id" not in beat:
                warnings.append(f"Beat[{i}]: edit_op={beat['edit_op']!r} should specify 'target_msg_id'")

        # 1. Voiceless protagonists invariant (Hilbert & Rosa NEVER emit dialogue)
        if kind == "dialogue":
            if not speaker:
                errors.append(f"Beat[{i}]: dialogue beat missing 'speaker'")
            elif speaker in voiceless_ids:
                errors.append(
                    f"Beat[{i}]: VOICELESS VIOLATION — {speaker!r} cannot have spoken dialogue ({text!r})"
                )
            if not text.strip():
                errors.append(f"Beat[{i}]: dialogue beat has empty text")
            if re.search(r"(?:^|\[PAGE\])\s*(?:Hilbert|Rosa|\[HILBERT\]|\[ROSA\])\s*:", text):
                errors.append(f"Beat[{i}]: VOICELESS VIOLATION — protagonist speech prefix in text")

        # 2. Narration-only black boxes invariant
        if kind == "narration":
            if not text.strip():
                errors.append(f"Beat[{i}]: narration beat has empty text")
            if SPEAKER_PREFIX_RE.search(text):
                errors.append(
                    f"Beat[{i}]: BLACK-BOX VIOLATION — character speech prefix inside narration box: {text!r}"
                )

        # 3. No dialogue or narration may claim Hilbert or Rosa spoke verbally
        if text and VOICELESS_SPEECH_CLAIM_RE.search(text):
            errors.append(f"Beat[{i}]: VOICELESS VIOLATION — text implies Hilbert/Rosa spoke: {text!r}")

        # 4. Gen 5 34-char line budget check
        if text and kind in ("narration", "dialogue"):
            for page in text.replace("[SCROLL]", "\n").split("[PAGE]"):
                for line in page.split("\n"):
                    if len(line) > GEN5_MAX_LINE_WIDTH:
                        errors.append(
                            f"Beat[{i}]: line exceeds {GEN5_MAX_LINE_WIDTH} chars ({len(line)}): {line!r}"
                        )

        # 5. De-AI-ify prose lint (Tier-2 words, "the way", em-dash density)
        if text:
            lower = text.lower()
            for word in AI_TELL_WORDS:
                if re.search(rf"\b{re.escape(word)}\b", lower):
                    errors.append(f"Beat[{i}]: AI-writing tell {word!r} in {text!r}")
            the_way_count += len(re.findall(r"\bthe way\b", lower))
            em_dash_count += text.count("--") + text.count("\u2014")

        # 6. Move beat structure
        if kind == "move":
            if not beat.get("actor"):
                errors.append(f"Beat[{i}]: move beat missing 'actor'")
            if not beat.get("moves"):
                errors.append(f"Beat[{i}]: move beat missing 'moves' list")

    if the_way_count > 1:
        warnings.append(f"de-aify-prose: 'the way' appears {the_way_count} times across scene")
    if em_dash_count > max(4, len(beats)):
        warnings.append(f"de-aify-prose: high dash density ({em_dash_count} dashes across {len(beats)} beats)")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings}


def check_continuity(
    *,
    act: str | None = None,
    characters_data: dict[str, Any] | None = None,
    timeline_data: dict[str, Any] | None = None,
    scenes_dir: Path = SCENES_DIR,
) -> dict[str, Any]:
    """Audit all recorded scenes in chronological order for invariants and continuity."""
    chars_doc = characters_data or load_characters()
    tl_doc = timeline_data or load_timeline()
    scenes = sorted(tl_doc["scenes"], key=lambda s: int(s["order"]))
    if act:
        scenes = [s for s in scenes if s["act"] == act]

    report_scenes: list[dict[str, Any]] = []
    all_errors: list[str] = []
    all_warnings: list[str] = []

    for sc in scenes:
        rec = load_recorded_scene(sc["id"], scenes_dir=scenes_dir)
        if rec is None:
            report_scenes.append({"scene_id": sc["id"], "status": "unrecorded"})
            continue
        vres = validate_scene_payload(
            sc["id"],
            rec,
            characters_data=chars_doc,
            timeline_data=tl_doc,
        )
        report_scenes.append(
            {
                "scene_id": sc["id"],
                "status": "ok" if vres["ok"] else "failed",
                "errors": vres["errors"],
                "warnings": vres["warnings"],
            }
        )
        all_errors.extend(f"{sc['id']}: {e}" for e in vres["errors"])
        all_warnings.extend(f"{sc['id']}: {w}" for w in vres["warnings"])

    return {
        "ok": len(all_errors) == 0,
        "recorded_count": sum(1 for r in report_scenes if r["status"] != "unrecorded"),
        "total_scenes": len(report_scenes),
        "errors": all_errors,
        "warnings": all_warnings,
        "scenes": report_scenes,
    }


def export_scene_to_script_sketch(scene_data: dict[str, Any]) -> str:
    """Render a recorded scene JSON into ready-to-paste `story_dialogue.py` & `ScriptBuilder` Python."""
    sid = scene_data["scene_id"].replace("-", "_")
    out: list[str] = [f"# === Exported Scene {scene_data['scene_id']}: {scene_data.get('title', '')} ==="]
    mod_plan = scene_data.get("modification_plan")
    if isinstance(mod_plan, dict):
        out.append(f"# Mode: MODIFY EXISTING SCENE ({mod_plan.get('scope', '')})")
        out.append(f"# Purpose: {mod_plan.get('narrative_purpose', '')}")
        out.append(f"# Anchor: {mod_plan.get('anchor_description', '')}")
        if mod_plan.get("preserved_elements"):
            out.append("# Preserved intact:")
            for item in mod_plan["preserved_elements"]:
                out.append(f"#   - {item}")
    dp = scene_data.get("director_plan") or {}
    if dp.get("backdrop_summary"):
        out.append(f"# Backdrop: {dp['backdrop_summary']}")
    if dp.get("actors"):
        out.append("# Stage placement:")
        for actor, pos in dp["actors"].items():
            out.append(f"#   {actor}: {pos}")
    out.append("")

    const_lines: list[str] = []
    sb_lines: list[str] = ["# ScriptBuilder / Patch sequence:"]
    msg_idx = 0
    for beat in scene_data.get("beats") or []:
        kind = beat["kind"]
        op_note = ""
        if beat.get("edit_op"):
            tgt = beat.get("target_msg_id")
            op_note = f"  # {beat['edit_op']} msg[{tgt}]" if tgt is not None else f"  # {beat['edit_op']}"
        if kind == "narration":
            msg_idx += 1
            cname = f"{sid}_NARRATE_{msg_idx}"
            const_lines.append(f"{cname} = {beat['text']!r}{op_note}")
            sb_lines.append(f"sb.system_msg(msg_{cname.lower()}){op_note}")
            sb_lines.append("sb.last_key_wait()")
            sb_lines.append("sb.system_msg_close()")
        elif kind == "dialogue":
            msg_idx += 1
            sp = (beat.get("speaker") or "npc").upper()
            cname = f"{sid}_{sp}_{msg_idx}"
            const_lines.append(f"{cname} = {beat['text']!r}{op_note}")
            uid = beat.get("actor_uid", f"UID_{sp}")
            sb_lines.append(f"sb.actor_msg(msg_{cname.lower()}, {uid}){op_note}")
            sb_lines.append("sb.last_key_wait()")
            sb_lines.append("sb.actor_msg_close()")
        elif kind == "emote":
            sb_lines.append(f"sb.actor_move({beat.get('actor_uid', beat.get('actor'))}, (({beat.get('emote', 'MOV_EXMARK')}, 1),))")
            sb_lines.append("sb.actor_move_wait()")
        elif kind == "move":
            steps = ", ".join(f"(MOV_WALK_{d.upper()}_8F, {cnt})" for d, cnt in beat["moves"])
            sb_lines.append(f"sb.actor_move({beat.get('actor_uid', beat.get('actor'))}, ({steps},))")
            sb_lines.append("sb.actor_move_wait()")

    out.extend(const_lines)
    out.append("")
    out.extend(sb_lines)
    return "\n".join(out)


def cmd_list_scenes(args: argparse.Namespace) -> int:
    tl = load_timeline()
    scenes = sorted(tl["scenes"], key=lambda s: int(s["order"]))
    if args.act != "all":
        scenes = [s for s in scenes if s["act"] == args.act]
    rows = []
    for s in scenes:
        rec = load_recorded_scene(s["id"]) is not None
        rows.append(
            {
                "id": s["id"],
                "order": s["order"],
                "act": s["act"],
                "scene_mode": s.get("scene_mode", "new"),
                "era": s["era"],
                "zone_id": s["vol3_zone_id"],
                "title": s["title"],
                "cast": s["cast"],
                "recorded": rec,
            }
        )
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    for r in rows:
        mark = "RECORDED" if r["recorded"] else "pending "
        mode = r["scene_mode"].upper()
        print(
            f"{r['order']:2d}. [{mark}] [{mode:8s}] {r['id']:6s} ({r['act']:4s} {r['era']} z={r['zone_id']:4d}) "
            f"{r['title']}  [cast: {', '.join(r['cast'])}]"
        )
    return 0


def cmd_scene_brief(args: argparse.Namespace) -> int:
    brief = build_scene_brief(args.scene_id)
    if args.json:
        print(json.dumps(brief, indent=2))
        return 0
    sc = brief["scene"]
    mode = brief["scene_mode"].upper()
    print(f"=== SCENE BRIEF: {sc['id']} — {sc['title']} [{mode}] ===")
    print(f"Act: {sc['act']} | Era: {sc['era']} | Zone: {sc['zone_id']} (Vol. III {sc['vol3_zone_id']}) — {sc['location_name']}")
    print(f"Subagents to spin up: {brief['agent_count']} (1 Director + 1 Narrator + {len(brief['cast_details'])} Characters)")
    if brief["scene_mode"] == "baseline":
        print("\nBASELINE SCENE: Canonical BW1/BW2/HGSS anchor ONLY — zero script modifications allowed.")
    elif brief["scene_mode"] == "modify" and brief.get("modification_charter"):
        ch = brief["modification_charter"]
        print("\n-- EXISTING-SCENE MODIFICATION CHARTER (Establish & Obey Up Front) --")
        print(f"  Narrative Purpose:      {ch.get('narrative_purpose')}")
        print(f"  Change Budget:          {ch.get('change_budget')} (max {ch.get('max_new_dialogue_beats')} new/edited dialogue beat(s))")
        anc = ch.get("anchor") or {}
        if anc:
            rng = anc.get("inspect_range")
            rng_cmd = f" --start {rng[0]} --end {rng[1]}" if rng and len(rng) == 2 else ""
            print(f"  Anchor:                 scr={anc.get('script_id')} txt={anc.get('text_bank')} — {anc.get('default_anchor')}")
            print(f"  Inspect Existing First: python3 tools/story/stage_inspect.py existing-script {sc['vol3_zone_id']}{rng_cmd}")
        if ch.get("must_preserve"):
            print("  Must Preserve Untouched:")
            for item in ch["must_preserve"]:
                print(f"    - {item}")
    print("\nCast:")
    for c in brief["cast_details"]:
        v_tag = " [VOICELESS]" if c["voiceless"] else ""
        print(f"  - {c['display_name']} (id={c['id']}, obj={c['obj_id']}{v_tag}): {c['role']}")
    print(f"\nStage Notes:\n  {sc['stage_notes']}")
    if sc.get("offscreen_before"):
        print("\nOff-screen events immediately preceding this scene:")
        for ev in sc["offscreen_before"]:
            print(f"  - [{ev['character']}] {ev['event']}")
    print("\nRequired Narrative & Mechanical Outcomes:")
    for out_item in sc.get("required_outcomes") or []:
        print(f"  - {out_item}")
    if sc.get("foreshadowing"):
        print(f"\nForeshadowing tags: {', '.join(sc['foreshadowing'])}")
    return 0


def cmd_dossier(args: argparse.Namespace) -> int:
    d = build_character_dossier(
        args.character,
        as_of_scene=args.as_of or None,
        max_samples=args.samples,
        include_rom_samples=not args.no_rom,
    )
    if args.json:
        print(json.dumps(d, indent=2))
        return 0
    v_str = "VOICELESS (physical actions/gestures ONLY — NEVER spoken dialogue)" if d["voiceless"] else "Speaking Character (white actor speech balloons)"
    print(f"=== CHARACTER DOSSIER: {d['display_name']} ({d['character_id']}) [as of: {d['as_of_scene'] or 'FULL STORY'}] ===")
    print(f"Role: {d['role']}")
    print(f"Sprite obj_id: {d['obj_id']} | Mode: {v_str}")
    print(f"\nVoice & Cadence:\n  {d['voice_cadence']}")
    print("\nCore Motives:")
    for m in d["core_motives"]:
        print(f"  - {m}")
    print("\nNever Says / Guardrails:")
    for n in d["never_says"]:
        print(f"  - {n}")
    print("\nRelationships:")
    for other, rel in d["relationships"].items():
        print(f"  - {other}: {rel}")
    print("\nArc Up To This Point:")
    for act_k, txt in d["arc_so_far"].items():
        print(f"  - {act_k}: {txt}")
    print("\nPast On-Screen Scenes Witnessed:")
    for sc in d["past_onscreen_scenes"]:
        print(f"  - {sc['scene_id']} ({sc['location']}): {sc['title']}")
    if not d["past_onscreen_scenes"]:
        print("  (First on-screen appearance)")
    print("\nOff-Screen Actions Leading Up To Now:")
    for ev in d["offscreen_actions_to_date"]:
        print(f"  - [before {ev['before_scene']}] {ev['event']}")
    if not d["offscreen_actions_to_date"]:
        print("  (None logged yet)")
    if d["recorded_scene_memories"]:
        print("\nRecorded Ledger Memories From Earlier Played Scenes:")
        for mem in d["recorded_scene_memories"]:
            print(f"  - {mem['scene_id']} ({mem['title']}): update={mem['update']!r} ({len(mem['lines_spoken'])} lines)")
    if d["canonical_verbatim_samples"]:
        print(f"\nCanonical Verbatim Dialogue Samples ({len(d['canonical_verbatim_samples'])} pulled from ROM/Catalog):")
        for s in d["canonical_verbatim_samples"]:
            print(f"  * [{s['source']}] \"{s['text']}\"")
    return 0


def cmd_record_scene(args: argparse.Namespace) -> int:
    in_path = Path(args.input)
    payload = json.loads(in_path.read_text(encoding="utf-8"))
    payload["scene_id"] = args.scene_id
    vres = validate_scene_payload(args.scene_id, payload)

    if args.validate_stage and vres["ok"]:
        from tools.story.stage_inspect import RomStageLoader, _resolve_era_and_zone, simulate_path

        tl = load_timeline()
        sc = next(s for s in tl["scenes"] if s["id"] == args.scene_id)
        era, raw_zid = _resolve_era_and_zone(int(sc["vol3_zone_id"]), sc["era"])
        loader = RomStageLoader(era=era)
        zone = loader.get_zone(raw_zid)
        entities = loader.get_entities(zone)
        dp_actors = (payload.get("director_plan") or {}).get("actors") or {}
        # Check every move beat against real ROM collision grid
        actor_pos: dict[str, tuple[int, int]] = {}
        for aname, info in dp_actors.items():
            if isinstance(info, dict) and "x" in info and "z" in info:
                actor_pos[aname.lower()] = (int(info["x"]), int(info["z"]))
        for idx, beat in enumerate(payload.get("beats") or []):
            if beat.get("kind") == "move":
                akey = beat["actor"].lower()
                if akey in actor_pos:
                    sx, sz = actor_pos[akey]
                    moves = [(str(d).upper(), int(c)) for d, c in beat["moves"]]
                    pad = sum(c for _, c in moves) + 4
                    tiles = loader.load_tiles_window(zone, max(0, sx - pad), sx + pad, max(0, sz - pad), sz + pad)
                    sim = simulate_path(tiles, (sx, sz), moves, triggers=entities["triggers"])
                    if not sim["ok"]:
                        vres["ok"] = False
                        vres["errors"].extend(f"Beat[{idx}] stage check ({akey}): {e}" for e in sim["errors"])
                    else:
                        actor_pos[akey] = (sim["end"][0], sim["end"][1])

    if not vres["ok"]:
        print(f"[FAIL] Scene {args.scene_id} failed validation:", file=sys.stderr)
        for e in vres["errors"]:
            print(f"  ERROR: {e}", file=sys.stderr)
        for w in vres["warnings"]:
            print(f"  WARN:  {w}", file=sys.stderr)
        return 1

    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SCENES_DIR / f"{args.scene_id}.json"
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Recorded scene {args.scene_id} -> {out_path}")
    for w in vres["warnings"]:
        print(f"  WARN: {w}")
    return 0


def cmd_continuity_check(args: argparse.Namespace) -> int:
    res = check_continuity(act=None if args.act == "all" else args.act)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["ok"] else "FAIL"
        print(f"[{status}] Continuity check: {res['recorded_count']}/{res['total_scenes']} scenes recorded")
        for e in res["errors"]:
            print(f"  ERROR: {e}")
        for w in res["warnings"]:
            print(f"  WARN:  {w}")
    return 0 if res["ok"] else 1


def cmd_export_dialogue(args: argparse.Namespace) -> int:
    tl = load_timeline()
    scenes = sorted(tl["scenes"], key=lambda s: int(s["order"]))
    if args.scene:
        targets = [args.scene]
    else:
        targets = [s["id"] for s in scenes if args.act == "all" or s["act"] == args.act]

    exported = 0
    for sid in targets:
        rec = load_recorded_scene(sid)
        if rec is None:
            continue
        print(export_scene_to_script_sketch(rec))
        print()
        exported += 1
    if exported == 0:
        print("# No recorded scenes matched selection (run `record-scene` first).")
    return 0




def lint_compiled_sources(root: Path | None = None) -> list[str]:
    """Lint all compiled Vol. III dialogue modules and player-facing C/patch strings."""
    import importlib

    base = root if root is not None else ROOT
    errors: list[str] = []
    banned_dashes = ("--", "\u2014", "\u2013")
    banned_meta = re.compile(
        r"\b(postgame|open-era|open era|open eras|act\s+[123i]+|campaign|legacy\s+vault|vault\s+[12]|lv\.\s*\d+|registry|\bid\b|only the mind|never sends bodies|mind snaps|mind folds|mind returns|sends a mind|sends my mind|owner lock)\b",
        re.I,
    )
    unaccented_poke = re.compile(r"\b(Pokemon|Pokedex)\b")

    def _check(label: str, text: str) -> None:
        for d in banned_dashes:
            if d in text:
                errors.append(f"{label}: banned dash {d!r}")
        m = banned_meta.search(text)
        if m:
            errors.append(f"{label}: out-of-universe term {m.group(0)!r}")
        if re.search(r",\s+yet\b", text, re.I):
            errors.append(f"{label}: banned ', yet ' prose crutch")
        m2 = unaccented_poke.search(text)
        if m2:
            errors.append(f"{label}: unaccented {m2.group(0)!r} (use acute é)")

    sd = importlib.import_module("tools.vol3.story_dialogue")
    for name, text in sd.ALL_DIALOGUE_STRINGS:
        _check(f"story_dialogue.{name}", text)

    sj = importlib.import_module("tools.vol3.story_johto_siege")
    for name, text in sj.ALL_SIEGE_DIALOGUE_STRINGS:
        _check(f"story_johto_siege.{name}", text)

    sa = importlib.import_module("tools.vol3.story_act2_and_gyms")
    for item in sa.ALL_ACT2_AND_GYM_PATCHES:
        _check(f"story_act2_and_gyms.{item.key}", item.text)

    se = importlib.import_module("tools.vol3.story_act3_expansion")
    for name, text in se.ALL_EXPANSION_DIALOGUE:
        _check(f"story_act3_expansion.{name}", text)

    c_targets = (
        ("compat/boundless-vol3/src/vol3_fracture.c", r'vol3_ui_show_notice\([^,]+,\s*"([^"]+)"'),
        ("compat/boundless-vol3/src/vol3_campaign.c", r'msg\s*=\s*"([^"]+)"'),
        ("compat/boundless-vol3/patches/0004-protagonist-journeys.patch", r'^\+\s*"([^"]+)"'),
    )
    for rel, pat in c_targets:
        fp = base / rel
        if not fp.is_file():
            continue
        raw = fp.read_text(encoding="utf-8", errors="replace")
        for idx, m in enumerate(re.finditer(pat, raw, re.M)):
            literal = m.group(1)
            if any(tok in literal for tok in ("%s", "%d", "0x")) and len(literal) < 12:
                continue
            _check(f"{rel}#{idx}", literal)
    return errors


def cmd_lint_compiled(args: argparse.Namespace) -> int:
    errors = lint_compiled_sources()
    if errors:
        print(f"FAIL: {len(errors)} compiled-dialogue/C-string issue(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("PASS: all compiled Vol. III dialogue modules and C UI strings are clean.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("list-scenes", help="List ordered story scenes and ledger status")
    pl.add_argument("--act", choices=("all", "act1", "act2", "act3"), default="all")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_list_scenes)

    pb = sub.add_parser("scene-brief", help="Produce Director/Narrator/Cast briefing packet for a scene")
    pb.add_argument("scene_id")
    pb.add_argument("--json", action="store_true")
    pb.set_defaults(func=cmd_scene_brief)

    pd = sub.add_parser("dossier", help="Build time-gated Character Actor seed packet with real canonical quotes")
    pd.add_argument("character")
    pd.add_argument("--as-of", default="", help="Scene ID cutoff (prevents future spoilers!)")
    pd.add_argument("--samples", type=int, default=12, help="Max canonical verbatim dialogue samples to pull")
    pd.add_argument("--no-rom", action="store_true", help="Skip ROM/SQLite quote extraction")
    pd.add_argument("--json", action="store_true")
    pd.set_defaults(func=cmd_dossier)

    pr = sub.add_parser("record-scene", help="Validate and save a performed scene JSON into the story ledger")
    pr.add_argument("scene_id")
    pr.add_argument("--input", required=True, help="Path to performed scene JSON")
    pr.add_argument("--validate-stage", action="store_true", help="Also verify move paths against real ROM collision")
    pr.set_defaults(func=cmd_record_scene)

    pc = sub.add_parser("continuity-check", help="Audit all recorded scenes for continuity and rule compliance")
    pc.add_argument("--act", choices=("all", "act1", "act2", "act3"), default="all")
    pc.add_argument("--json", action="store_true")
    pc.set_defaults(func=cmd_continuity_check)

    plc = sub.add_parser("lint-compiled", help="Lint all compiled Vol. III dialogue modules and C UI strings")
    plc.set_defaults(func=cmd_lint_compiled)

    pe = sub.add_parser("export-dialogue", help="Export recorded scenes into Gen 5 dialogue & ScriptBuilder sketches")
    pe.add_argument("--scene", default="")
    pe.add_argument("--act", choices=("all", "act1", "act2", "act3"), default="all")
    pe.set_defaults(func=cmd_export_dialogue)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
