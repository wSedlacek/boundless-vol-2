/**
 * Normalize display labels (Pokémon names, items, abilities, moves) into
 * compact ASCII lookup keys: NFD strip diacritics + lowercase + strip non-alphanumerics.
 */
export function normalizeKey(s: string | null | undefined): string {
  return String(s ?? '')
    .normalize('NFD')
    .replaceAll(/[\u0300-\u036F]/g, '')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]/g, '');
}
