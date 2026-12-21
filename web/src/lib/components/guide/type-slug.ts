export function typeSlug(raw: string): string {
  const clean = raw
    .trim()
    .toLowerCase()
    .replaceAll(/[^a-z]/g, '');
  return clean || 'normal';
}
