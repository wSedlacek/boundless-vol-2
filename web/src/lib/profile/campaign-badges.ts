export function campaignBadgeMasks(profile: {
  vol3?: { era: string; bw1BadgeMask: number } | null;
  unovaBadgeMask: number;
  johtoBadgeMask: number;
}) {
  return {
    bw1BadgeMask: profile.vol3?.bw1BadgeMask ?? 0,
    unovaBadgeMask: profile.vol3?.era === 'bw1' ? 0 : profile.unovaBadgeMask || 0,
    johtoBadgeMask: profile.johtoBadgeMask || 0,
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
  return {
    bw1Badges,
    unovaBadges,
    johtoBadges,
    badges: bw1Badges + unovaBadges + johtoBadges,
    badgeTotal: profile.vol3 ? 24 : 16,
  };
}

interface BadgeSummary {
  badges?: number;
  badgeTotal?: number;
  bw1Badges?: number;
  unovaBadges?: number;
  johtoBadges?: number;
}

export function badgeScore(row: BadgeSummary) {
  const earned = Number(row.badges) || 0;
  const total = row.badgeTotal === 24 || earned > 16 ? 24 : 16;
  return earned + '/' + total;
}

export function badgeBreakdown(row: BadgeSummary) {
  const unova = (Number(row.unovaBadges) || 0) + ' Unova';
  const johto = (Number(row.johtoBadges) || 0) + ' Johto';
  return row.badgeTotal === 24
    ? `${Number(row.bw1Badges) || 0} Act 1 · ${Number(row.unovaBadges) || 0} Act 2 · ${johto}`
    : `${unova} · ${johto}`;
}
