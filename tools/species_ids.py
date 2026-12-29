"""Convert between the ROM's species IDs and National Dex numbers.

Name every variable after the number it holds:

  national_dex    National Dex number, 1..1025. For display, LiveSync and online trades.
  rom_species     Species ID in the ROM and in saves: 1..649, then 710..1085 for Gen 6-9.
  personal_index  Row of the personal table (a/0/1/6), one per species and form.
                  A base form's row is its rom_species.

Gen 6-9 rom_species are not in National Dex order (710 is Froakie, #656), so
`rom_species - 60` is always wrong. shared/species_ids.h is the C counterpart.
"""
from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from pathlib import Path

NATIONAL_DEX_LAST = 1025
ROM_SPECIES_VANILLA_LAST = 649
ROM_SPECIES_EXT_FIRST = 710
ROM_SPECIES_EXT_LAST = 1085

POKEDEX_ENTRIES = Path(__file__).resolve().parents[1] / 'data/unwritten/base/pokedex_entries.json'


class SpeciesIds:
    """Every species the ROM defines. Iterates over rom_species; an unknown number raises KeyError."""

    def __init__(self, ext_national_dex: Mapping[int, int]):
        self._national_dex = {i: i for i in range(1, ROM_SPECIES_VANILLA_LAST + 1)} | dict(ext_national_dex)
        self._rom_species = {national_dex: rom_species for rom_species, national_dex in self._national_dex.items()}
        ext = range(ROM_SPECIES_EXT_FIRST, ROM_SPECIES_EXT_LAST + 1)
        if set(ext_national_dex) != set(ext) or set(self._rom_species) != set(range(1, NATIONAL_DEX_LAST + 1)):
            raise ValueError('rom_species and National Dex numbers must map one to one')

    @classmethod
    def load(cls) -> SpeciesIds:
        entries = json.loads(POKEDEX_ENTRIES.read_text(encoding='utf-8'))['species']
        return cls({
            entry['rom_sid']: int(national_dex)
            for national_dex, entry in entries.items()
            if entry['rom_sid'] >= ROM_SPECIES_EXT_FIRST
        })

    def to_national_dex(self, rom_species: int) -> int:
        return self._national_dex[rom_species]

    def to_rom_species(self, national_dex: int) -> int:
        return self._rom_species[national_dex]

    @property
    def ext_national_dex(self) -> list[int]:
        """National Dex numbers of rom_species 710..1085, in order."""
        return [self._national_dex[i] for i in range(ROM_SPECIES_EXT_FIRST, ROM_SPECIES_EXT_LAST + 1)]

    def __contains__(self, rom_species: object) -> bool:
        return rom_species in self._national_dex

    def __iter__(self) -> Iterator[int]:
        return iter(self._national_dex)
