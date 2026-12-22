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

export function esc(s: string | number | boolean | null | undefined): string {
  const text = String(s ?? '');
  if (!/[&<>"']/.test(text)) {
    return text;
  }
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

/** Fold case, spacing and curly apostrophes. Keeps the punctuation that tells places apart. */
export function normalizePlace(name: string | null | undefined): string {
  return String(name ?? '')
    .toLowerCase()
    .replaceAll(/[’‘]/g, "'")
    .replaceAll(/\s+/g, ' ')
    .trim();
}

export function formatHours(seconds: number): string {
  return `${Math.floor(seconds / 3600)}h ${String(Math.floor((seconds % 3600) / 60)).padStart(2, '0')}m`;
}
