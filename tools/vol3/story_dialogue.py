"""Loader for Boundless Black 2 Vol. III story scenes & world-building data.

All scene dialogue lives in `data/vol3/story/scenes/<SCENE_ID>.json` and non-scene
ambient/gate/catalog data lives in `data/vol3/story/world_building.json` (single
source of truth). Every Vol. III script builder reads directly from these files.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORY_DATA_DIR = ROOT / "data" / "vol3" / "story"
SCENES_DIR = STORY_DATA_DIR / "scenes"
WORLD_BUILDING_JSON_PATH = STORY_DATA_DIR / "world_building.json"
GYM_LEADERS_JSON_PATH = STORY_DATA_DIR / "gym_leaders.json"


def load_story_json(filename: str) -> dict:
    """Load a canonical Vol. III story JSON file from `data/vol3/story/`."""
    return json.loads((STORY_DATA_DIR / filename).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_all_scene_strings() -> dict[str, str]:
    """Load every keyed dialogue/choice string from `data/vol3/story/scenes/*.json` + `world_building.json`.

    Fails closed on duplicate keys across scene or world-building files.
    """
    out: dict[str, str] = {}
    for path in sorted(SCENES_DIR.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for beat in doc.get("beats", ()):
            key = beat.get("key")
            if key:
                if key in out:
                    raise ValueError(f"Duplicate scene string key {key!r} in {path.name}")
                out[str(key)] = str(beat["text"])
            opt_keys = beat.get("option_keys")
            if opt_keys:
                opts = beat.get("options", ())
                if len(opt_keys) != len(opts):
                    raise ValueError(f"Mismatched option_keys/options in {path.name}")
                for k, val in zip(opt_keys, opts, strict=True):
                    if k in out:
                        raise ValueError(f"Duplicate scene option key {k!r} in {path.name}")
                    out[str(k)] = str(val)
    wb = load_story_json("world_building.json")
    for k, val in wb.get("strings", {}).items():
        if k in out:
            raise ValueError(f"Duplicate string key {k!r} in world_building.json")
        out[str(k)] = str(val)
    return out


def load_scene_rom_patches() -> list[dict]:
    """Load surgical ROM dialogue patches directly from `data/vol3/story/scenes/*.json`."""
    patches: list[dict] = []
    for path in sorted(SCENES_DIR.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for beat in doc.get("beats", ()):
            rp = beat.get("rom_patch")
            if rp:
                entry = dict(rp)
                entry["key"] = str(beat["key"])
                entry["text"] = str(beat["text"])
                patches.append(entry)
    return patches


@dataclass(frozen=True)
class CatalogDialogueRef:
    """Pointer to a literal HGSS line in `build/johto_reference/johto_catalog.sqlite`.

    Git stores only catalog coordinates plus a concise original fallback string
    for ROM-free CI; local builds resolve the literal HGSS dialogue from SQLite
    and wrap it cleanly to <= 34 characters per line for Gen 5 text balloons.
    """

    key: str
    source_slug: str
    bank_id: int
    entry_id: int
    fallback_text: str


_WORLD_DOC = load_story_json("world_building.json")
_STRINGS: dict[str, str] = load_all_scene_strings()

ACCUMULA_QUESTION_TEXT: str = _STRINGS['ACCUMULA_QUESTION_TEXT']
ACCUMULA_CHOICE_TRUTH: str = _STRINGS['ACCUMULA_CHOICE_TRUTH']
ACCUMULA_CHOICE_IDEALS: str = _STRINGS['ACCUMULA_CHOICE_IDEALS']
ACCUMULA_REPLY_TRUTH: str = _STRINGS['ACCUMULA_REPLY_TRUTH']
ACCUMULA_REPLY_IDEALS: str = _STRINGS['ACCUMULA_REPLY_IDEALS']
BW1_NIMBASA_N_FORESHADOW: str = _STRINGS['BW1_NIMBASA_N_FORESHADOW']
BW1_MISTRALTON_N_FORESHADOW: str = _STRINGS['BW1_MISTRALTON_N_FORESHADOW']
BW2_ASPERTIA_CHEREN_FORESHADOW: str = _STRINGS['BW2_ASPERTIA_CHEREN_FORESHADOW']
BW2_ASPERTIA_CHEREN_PARADOX_TEXT: str = _STRINGS['BW2_ASPERTIA_CHEREN_PARADOX_TEXT']
BW2_ROUTE4_COLRESS_FORESHADOW: str = _STRINGS['BW2_ROUTE4_COLRESS_FORESHADOW']
ASPERTIA_MOM_WAKEUP_TEXT: str = _STRINGS['ASPERTIA_MOM_WAKEUP_TEXT']
ASPERTIA_POKEDEX_GLITCH_TEXT: str = _STRINGS['ASPERTIA_POKEDEX_GLITCH_TEXT']
ASPERTIA_ROUTE19_GUARD_TEXT: str = _STRINGS['ASPERTIA_ROUTE19_GUARD_TEXT']
BIANCA_ACT3_AUTH_TEXT: str = _STRINGS['BIANCA_ACT3_AUTH_TEXT']
BIANCA_STARTER_GROOKEY: str = _STRINGS['BIANCA_STARTER_GROOKEY']
BIANCA_STARTER_FENNEKIN: str = _STRINGS['BIANCA_STARTER_FENNEKIN']
BIANCA_STARTER_POPPLIO: str = _STRINGS['BIANCA_STARTER_POPPLIO']
BIANCA_GOT_GROOKEY_TEXT: str = _STRINGS['BIANCA_GOT_GROOKEY_TEXT']
BIANCA_GOT_FENNEKIN_TEXT: str = _STRINGS['BIANCA_GOT_FENNEKIN_TEXT']
BIANCA_GOT_POPPLIO_TEXT: str = _STRINGS['BIANCA_GOT_POPPLIO_TEXT']
BIANCA_ACT3_SENDOFF_TEXT: str = _STRINGS['BIANCA_ACT3_SENDOFF_TEXT']
BIANCA_ACT3_REMINDER_TEXT: str = _STRINGS['BIANCA_ACT3_REMINDER_TEXT']
CASTELIA_PIER_N_TEXT: str = _STRINGS['CASTELIA_PIER_N_TEXT']
OLIVINE_HARBOR_N_TEXT: str = _STRINGS['OLIVINE_HARBOR_N_TEXT']
BURNED_TOWER_N_TEXT: str = _STRINGS['BURNED_TOWER_N_TEXT']
RADIO_TOWER_N_TEXT: str = _STRINGS['RADIO_TOWER_N_TEXT']
OLIVINE_HARBOR_CLUE_TEXT: str = _STRINGS['OLIVINE_HARBOR_CLUE_TEXT']
ECRUTEAK_CLUE_TEXT: str = _STRINGS['ECRUTEAK_CLUE_TEXT']
BURNED_TOWER_CLUE_TEXT: str = _STRINGS['BURNED_TOWER_CLUE_TEXT']
RADIO_TOWER_COLRESS_CLUE_TEXT: str = _STRINGS['RADIO_TOWER_COLRESS_CLUE_TEXT']
RADIO_TOWER_COLRESS_EARLY_TEXT: str = _STRINGS['RADIO_TOWER_COLRESS_EARLY_TEXT']
DRAGONS_DEN_N_ARRIVE_TEXT: str = _STRINGS['DRAGONS_DEN_N_ARRIVE_TEXT']
DRAGONS_DEN_N_PLAN_TEXT: str = _STRINGS['DRAGONS_DEN_N_PLAN_TEXT']
DRAGONS_DEN_HILBERT_WAIT_R1_TEXT: str = _STRINGS['DRAGONS_DEN_HILBERT_WAIT_R1_TEXT']
DRAGONS_DEN_HILBERT_WAIT_R2_TEXT: str = _STRINGS['DRAGONS_DEN_HILBERT_WAIT_R2_TEXT']
DRAGONS_DEN_HILBERT_POST_TEXT: str = _STRINGS['DRAGONS_DEN_HILBERT_POST_TEXT']
DRAGONS_DEN_ROSA_WAIT_R1_TEXT: str = _STRINGS['DRAGONS_DEN_ROSA_WAIT_R1_TEXT']
DRAGONS_DEN_ROSA_WAIT_R2_TEXT: str = _STRINGS['DRAGONS_DEN_ROSA_WAIT_R2_TEXT']
DRAGONS_DEN_ROSA_POST_TEXT: str = _STRINGS['DRAGONS_DEN_ROSA_POST_TEXT']
ILEX_SHRINE_INSCRIPTION_TEXT: str = _STRINGS['ILEX_SHRINE_INSCRIPTION_TEXT']
ILEX_SHRINE_CELEBI_TEXT: str = _STRINGS['ILEX_SHRINE_CELEBI_TEXT']
ILEX_SHRINE_RETURN1_NARRATE_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_NARRATE_TEXT']
ILEX_SHRINE_RETURN1_PROMPT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_PROMPT_TEXT']
ILEX_SHRINE_RETURN1_CONFIRM_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_CONFIRM_TEXT']
ILEX_SHRINE_RETURN1_DEPART_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_DEPART_TEXT']
ILEX_SHRINE_RETURN2_PUZZLED_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_PUZZLED_TEXT']
ILEX_SHRINE_RETURN2_PUZZLED_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_PUZZLED_HILBERT_TEXT']
ILEX_SHRINE_RETURN2_PROMPT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_PROMPT_TEXT']
ILEX_SHRINE_RETURN2_PARADOX_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_PARADOX_TEXT']
ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT']
ILEX_SHRINE_RETURN2_CONFIRM_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_CONFIRM_TEXT']
ILEX_SHRINE_RETURN2_DEPART_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_DEPART_TEXT']
ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT']
ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT']
ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT']
ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT']
ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT']
ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT']
ILEX_SHRINE_RETURN2_CONFIRM_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_CONFIRM_HILBERT_TEXT']
ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT: str = _STRINGS['ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT']
ILEX_SHRINE_WAIT_TEXT: str = _STRINGS['ILEX_SHRINE_WAIT_TEXT']
ILEX_SHRINE_TRUE_ENDING_TEXT: str = _STRINGS['ILEX_SHRINE_TRUE_ENDING_TEXT']
ACCUMULA_RETURN2_ARRIVAL_TEXT: str = _STRINGS['ACCUMULA_RETURN2_ARRIVAL_TEXT']
ACCUMULA_RETURN2_CHALLENGE_TEXT: str = _STRINGS['ACCUMULA_RETURN2_CHALLENGE_TEXT']
ACCUMULA_RETURN2_OPT_TRUTH: str = _STRINGS['ACCUMULA_RETURN2_OPT_TRUTH']
ACCUMULA_RETURN2_OPT_IDEALS: str = _STRINGS['ACCUMULA_RETURN2_OPT_IDEALS']
ACCUMULA_RETURN2_OPT_NEGATE: str = _STRINGS['ACCUMULA_RETURN2_OPT_NEGATE']
ACCUMULA_RETURN2_LOOP_WARN_TEXT: str = _STRINGS['ACCUMULA_RETURN2_LOOP_WARN_TEXT']
ACCUMULA_RETURN2_REFUSAL_TEXT: str = _STRINGS['ACCUMULA_RETURN2_REFUSAL_TEXT']
ACCUMULA_RETURN2_N_REALIZE_TEXT: str = _STRINGS['ACCUMULA_RETURN2_N_REALIZE_TEXT']
ACCUMULA_RETURN2_NEGATED_TEXT: str = _STRINGS['ACCUMULA_RETURN2_NEGATED_TEXT']
JOHTO_OLIVINE_SS_AQUA_FALLBACK: str = _STRINGS['JOHTO_OLIVINE_SS_AQUA_FALLBACK']
JOHTO_OLIVINE_FERRY_SAILOR_TEXT: str = _STRINGS['JOHTO_OLIVINE_FERRY_SAILOR_TEXT']
JOHTO_OLIVINE_REDCAP_SAILOR_TEXT: str = _STRINGS['JOHTO_OLIVINE_REDCAP_SAILOR_TEXT']
JOHTO_CIANWOOD_COAST_TEXT: str = _STRINGS['JOHTO_CIANWOOD_COAST_TEXT']
JOHTO_AZALEA_KURT_BALLS_FALLBACK: str = _STRINGS['JOHTO_AZALEA_KURT_BALLS_FALLBACK']
JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK: str = _STRINGS['JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK']
JOHTO_AZALEA_SHRINE_HUM_TEXT: str = _STRINGS['JOHTO_AZALEA_SHRINE_HUM_TEXT']
JOHTO_SLOWPOKE_WELL_CALM_TEXT: str = _STRINGS['JOHTO_SLOWPOKE_WELL_CALM_TEXT']
JOHTO_GOLDENROD_WHITNEY_FALLBACK: str = _STRINGS['JOHTO_GOLDENROD_WHITNEY_FALLBACK']
JOHTO_GOLDENROD_STATIC_LOCAL_TEXT: str = _STRINGS['JOHTO_GOLDENROD_STATIC_LOCAL_TEXT']
JOHTO_RADIO_1F_RECEPTION_TEXT: str = _STRINGS['JOHTO_RADIO_1F_RECEPTION_TEXT']
JOHTO_RADIO_2F_LULLABY_FALLBACK: str = _STRINGS['JOHTO_RADIO_2F_LULLABY_FALLBACK']
JOHTO_RADIO_2F_STAFF_TEXT: str = _STRINGS['JOHTO_RADIO_2F_STAFF_TEXT']
JOHTO_MAHOGANY_SHORE_UNEASE_TEXT: str = _STRINGS['JOHTO_MAHOGANY_SHORE_UNEASE_TEXT']
JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT: str = _STRINGS['JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT']
JOHTO_LAKE_OF_RAGE_SIGN_TEXT: str = _STRINGS['JOHTO_LAKE_OF_RAGE_SIGN_TEXT']
JOHTO_LAKE_OF_RAGE_GURU_FALLBACK: str = _STRINGS['JOHTO_LAKE_OF_RAGE_GURU_FALLBACK']
JOHTO_BLACKTHORN_CLAN_FALLBACK: str = _STRINGS['JOHTO_BLACKTHORN_CLAN_FALLBACK']
JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT: str = _STRINGS['JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT']
JOHTO_BLACKTHORN_ELDER_TEXT: str = _STRINGS['JOHTO_BLACKTHORN_ELDER_TEXT']
JOHTO_DRAGON_SHRINE_OLD_MAN_TEXT: str = _STRINGS['JOHTO_DRAGON_SHRINE_OLD_MAN_TEXT']

JOHTO_CATALOG_DIALOGUE_REFS: dict[str, CatalogDialogueRef] = {
    entry["key"]: CatalogDialogueRef(
        key=entry["key"],
        source_slug=entry["source_slug"],
        bank_id=int(entry["bank_id"]),
        entry_id=int(entry["entry_id"]),
        fallback_text=_STRINGS[entry["fallback_key"]],
    )
    for entry in _WORLD_DOC["johto_catalog_refs"]
}

JOHTO_WORLD_DIALOGUE_TEXTS: dict[str, str] = {
    world_key: _STRINGS[str_key]
    for world_key, str_key in _WORLD_DOC["johto_world_dialogue_keys"].items()
}

ALL_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = tuple(_STRINGS.items())
