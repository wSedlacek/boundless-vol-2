import { esc } from '../../text-utils';
import type { GymBadgeMeta } from '../../types';

type BadgeSize = 'case' | 'card' | 'kicker' | 'trainer';
export function badgeArtClass(badge: GymBadgeMeta, size: BadgeSize) {
  return `gb-art ${size === 'trainer' ? 'trm-badge-art' : 'gb-art-' + size} gb-bg-${badge.slug}`;
}

export function badgeArt(badge: GymBadgeMeta, size: BadgeSize) {
  const title = size === 'kicker' && badge.gym ? badge.name + ' · ' + badge.gym : badge.name;
  return `<i class="${esc(badgeArtClass(badge, size))}" role="img" aria-label="${esc(badge.name)}" title="${esc(title)}"></i>`;
}

export function chapterBadges(badges: readonly GymBadgeMeta[]) {
  return badges.length
    ? `<span class="ch-kicker-badges">${badges.map((b) => badgeArt(b, 'kicker')).join('')}</span>`
    : '';
}
