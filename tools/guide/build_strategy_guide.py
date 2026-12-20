"""Compatibility shim re-exporting shared guide constants from `tools.guide.guide_constants`.

The standalone legacy HTML generator that previously lived here was superseded by
`tools/guide/build_full_guide.py` + `tools/guide/export_web_data.py` and removed.
"""
from __future__ import annotations

from tools.guide.guide_constants import (
    CHAPTER_META,
    MEGA_STONE_SPECIES,
    REGIONAL_FORM_SLUGS,
    TRAINER_SPRITES,
    TYPE_COLORS,
    js_str_attr,
)

__all__ = [
    'CHAPTER_META',
    'MEGA_STONE_SPECIES',
    'REGIONAL_FORM_SLUGS',
    'TRAINER_SPRITES',
    'TYPE_COLORS',
    'js_str_attr',
]
