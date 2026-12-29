import { unwrittenSinnohBadgesFromWork, UNWRITTEN_SINNOH_STORY_WORK } from '../unwritten-sync';

export function campaignBadgeMasks(profile: {
  unwritten?: { era: string; bw1BadgeMask: number } | null;
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  sinnohBadgeMask?: number;
  workVars?: Record<number, number>;
}) {
  const sinnohWork = Number(profile.workVars?.[UNWRITTEN_SINNOH_STORY_WORK] ?? 0);
  const sinnohFromWork = sinnohWork > 0 ? (1 << unwrittenSinnohBadgesFromWork(sinnohWork)) - 1 : 0;
  return {
    bw1BadgeMask: profile.unwritten?.bw1BadgeMask ?? 0,
    unovaBadgeMask: profile.unwritten?.era === 'bw1' ? 0 : profile.unovaBadgeMask || 0,
    johtoBadgeMask: profile.johtoBadgeMask || 0,
    sinnohBadgeMask: (profile.sinnohBadgeMask || 0) | sinnohFromWork,
  };
}

export function popcount(n: number): number {
  let c = 0;
  let x = n | 0;
  while (x) {
    x &= x - 1;
    c++;
  }
  return c;
}

export function campaignBadgeCounts(profile: Parameters<typeof campaignBadgeMasks>[0]) {
  const masks = campaignBadgeMasks(profile);
  const bw1Badges = popcount(masks.bw1BadgeMask & 255);
  const unovaBadges = popcount(masks.unovaBadgeMask & 255);
  const johtoBadges = popcount(masks.johtoBadgeMask & 255);
  const sinnohBadges = popcount(masks.sinnohBadgeMask & 255);
  return {
    bw1Badges,
    unovaBadges,
    johtoBadges,
    sinnohBadges,
    badges: bw1Badges + unovaBadges + johtoBadges + sinnohBadges,
    badgeTotal: profile.unwritten ? (sinnohBadges > 0 ? 32 : 24) : 16,
  };
}

interface BadgeSummary {
  badges?: number;
  badgeTotal?: number;
  bw1Badges?: number;
  unovaBadges?: number;
  johtoBadges?: number;
  sinnohBadges?: number;
}

export function badgeScore(row: BadgeSummary) {
  const earned = Number(row.badges) || 0;
  const total = row.badgeTotal === 32 || earned > 24 ? 32 : row.badgeTotal === 24 || earned > 16 ? 24 : 16;
  return earned + '/' + total;
}

export function badgeBreakdown(row: BadgeSummary) {
  const unova = (Number(row.unovaBadges) || 0) + ' Unova';
  const johto = (Number(row.johtoBadges) || 0) + ' Johto';
  const sinnoh = Number(row.sinnohBadges) || 0;
  if (row.badgeTotal === 32 || sinnoh > 0) {
    return `${Number(row.bw1Badges) || 0} Act 1 · ${Number(row.unovaBadges) || 0} Act 2 · ${johto} · ${sinnoh} Sinnoh`;
  }
  return row.badgeTotal === 24
    ? `${Number(row.bw1Badges) || 0} Act 1 · ${Number(row.unovaBadges) || 0} Act 2 · ${johto}`
    : `${unova} · ${johto}`;
}
