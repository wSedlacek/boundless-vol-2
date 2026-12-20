import { resolveDexSpecialAnchor } from './specific-anchors';

// Script names use the ROM's shorter character limit. Keep form names intact.
const aliases: Readonly<Record<string, string>> = {
  gougngfire: 'gougingfire',
  fezandipti: 'fezandipiti',
  walkngwake: 'walkingwake',
  ironbouldr: 'ironboulder',
};

export const staticChoices = (
  label: string,
  names: Readonly<Record<string, number>>,
): Array<{ id: number; level: number }> => {
  const choices = new Map<string, { id: number; level: number }>();

  for (const match of label
    .replace(/^Static:\s*/iu, '')
    .matchAll(/(?:^|\s+\/\s+)(?<species>.+?)\s*\(Lv\.?\s*(?<level>\d+)\)/giu)) {
    const key = (match[1] ?? '').toLowerCase().replaceAll(/[^a-z0-9]/gu, '');
    const id = names[aliases[key] ?? key];
    const level = Number(match[2]);

    if (id && level > 0 && level <= 100) {
      choices.set(`${id}-${level}`, { id, level });
    }
  }

  return [...choices.values()];
};

export const staticLocation = (raw: string): Readonly<{ zone: string; level: number; hint: string }> | null => {
  const [head = '', tip = ''] = raw.split('||');
  const match = /^⭐\s*(?<zone>.+?)\s+[-–—]\s+Static\s+Lv\.?\s*(?<level>\d+)/iu.exec(head);

  const zone = match?.groups?.['zone'];
  const level = match?.groups?.['level'];

  if (!zone || !level) {
    return null;
  }

  return { zone, level: Number(level), hint: tip.replace(/^.+?\(Lv\.?\s*\d+\)\s+[-–—]\s+/iu, '') };
};

// Appendix links and their walkthrough spreads share the species/form suffix.
// Some encounters only have a reference card or a route in the guide.
export function staticGuideAnchor(
  locations: readonly string[],
  level: number,
  zone: string,
  targets: Readonly<Record<string, string>> | null,
): string {
  const matches = locations.filter((raw) => staticLocation(raw)?.level === level);
  const entry = matches.length === 1 ? matches[0] : matches.find((raw) => staticLocation(raw)?.zone === zone);
  if (!entry) {
    return '';
  }

  const rawAnchor = entry.split('||').find((part) => part.startsWith('#'));
  if (!rawAnchor) {
    return '';
  }

  const anchor = resolveDexSpecialAnchor(rawAnchor, entry);
  const spread = anchor.replace(/^leg-/u, 'static-');
  if (targets?.[spread]) {
    return spread;
  }
  if (!targets || targets[anchor] || /^ch-\d+$/u.test(anchor)) {
    return anchor;
  }
  return '';
}

export const movesAtLevel = (learnset: ReadonlyArray<readonly number[]> | undefined, level: number): Array<number> => {
  const known = new Set<number>();

  for (const [learned, move] of learnset ?? []) {
    if (learned !== undefined && move !== undefined && learned <= level && move > 0) {
      known.delete(move);
      known.add(move);
    }
  }

  return [...known].slice(-4);
};

export const encounterStatRange = (base: number, lv: number, isHp: boolean, perfectIvs = false): Array<number> => {
  const minIv = perfectIvs ? 31 : 0;
  const maxIv = 31;

  if (isHp) {
    if (base === 1) {
      return [1, 1];
    }

    const mn = Math.floor(((2 * base + minIv) * lv) / 100) + lv + 10;
    const mx = Math.floor(((2 * base + maxIv) * lv) / 100) + lv + 10;

    return [mn, mx];
  }

  const mn = Math.floor((Math.floor(((2 * base + minIv) * lv) / 100) + 5) * 0.9);
  const mx = Math.floor((Math.floor(((2 * base + maxIv) * lv) / 100) + 5) * 1.1);

  return [mn, mx];
};
