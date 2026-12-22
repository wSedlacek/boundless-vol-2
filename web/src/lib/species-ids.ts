/** National Dex number, 1..1025. For display, LiveSync and online trades. `DexEntry.d`. */
export type NationalDex = number;

/** Species ID in the ROM and in saves: 1..649, then 710..1085 for Gen 6-9. Sprite keys (`710_f0`) start with it. */
export type RomSpecies = number;

/** Row of the ROM's personal table, one per species and form. `DexEntry.i`, `data-dex` and `mon:` tracker keys. */
export type PersonalIndex = number;

/** `sidToNat` in the guide data: the National Dex number of each romSpecies from 710 up, which are not in Dex order. */
export type ExtNationalDexTable = ReadonlyArray<NationalDex>;

type RawId = number | string | null | undefined;

const VANILLA_SPECIES_LAST = 649;
const ROM_SPECIES_EXT_FIRST = 710;
const NATIONAL_DEX_LAST = 1025;

/** 0 when the ROM has no such species. */
export function romSpeciesToNationalDex(raw: RawId, extNationalDex: ExtNationalDexTable = []): NationalDex {
  const romSpecies = Number(raw || 0);
  if (romSpecies >= 1 && romSpecies <= VANILLA_SPECIES_LAST) {
    return romSpecies;
  }
  return Number(extNationalDex[romSpecies - ROM_SPECIES_EXT_FIRST] || 0);
}

/** LiveSync sends National Dex numbers. Anything above the last one can only be a romSpecies. */
export function wireSpeciesToNationalDex(raw: RawId, extNationalDex?: ExtNationalDexTable): NationalDex {
  const species = Number(raw || 0);
  if (species >= 1 && species <= NATIONAL_DEX_LAST) {
    return species;
  }
  return species > NATIONAL_DEX_LAST ? romSpeciesToNationalDex(species, extNationalDex) : 0;
}

/** Every base form's personalIndex is its romSpecies, so 1..649 need no lookup. */
export function personalIndexToNationalDex(
  personalIndex: PersonalIndex,
  dexByPersonalIndex: Readonly<Record<number, { readonly d: NationalDex } | undefined>>,
): NationalDex {
  return dexByPersonalIndex[personalIndex]?.d ?? (personalIndex <= VANILLA_SPECIES_LAST ? personalIndex : 0);
}
