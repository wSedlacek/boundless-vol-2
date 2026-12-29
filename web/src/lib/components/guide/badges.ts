import { badgeArt } from './badge-art';
import { PF_DATA } from '../../data';
import type { PfData } from '../../types';
import { GYM_BADGES, esc } from '../../assets';
import type { GuideEdition } from '../../state.svelte';
import { ACT_ONE_BADGES } from '../../act-one-index';
import { ACT3_GYM_BY_SLUG } from '../../unwritten-sync';
import type { GymBadgeMeta } from '../../types';

type Badge = GymBadgeMeta & { anchor?: string };
interface BadgeMasks {
  bw1BadgeMask?: number;
  unovaBadgeMask?: number;
  johtoBadgeMask?: number;
}

export { campaignBadgeMasks } from '../../profile/campaign-badges';

export function badgeAtBit(data: PfData, region: 'bw1' | 'unova' | 'johto', bit: number) {
  if (region === 'bw1') {
    return ACT_ONE_BADGES[bit];
  }
  const id = (region === 'johto' ? data.johtoBadgeSlugs : data.unovaBadgeSlugs)?.[bit];
  return GYM_BADGES.find((b) => b.boss === id);
}

export function badgeProgress(
  edition: GuideEdition,
  tracker: Readonly<Record<string, number | boolean>>,
  masks?: BadgeMasks | null,
  data: PfData = PF_DATA,
) {
  const trilogy = edition === 'unwritten';
  function league(label: string, badges: readonly Badge[], mask = 0, order?: readonly string[]) {
    // Johto's walkthrough order differs from the save's flag order.
    const slots = badges.map((badge, i) => {
      const bit = order ? order.indexOf(badge.boss) : i;
      const act3Key = trilogy ? ACT3_GYM_BY_SLUG.get(badge.boss)?.trkKey : undefined;
      return {
        ...badge,
        earned: Boolean(
          (bit >= 0 && mask & (1 << bit)) || tracker['boss:' + badge.boss] || (act3Key && tracker[act3Key]),
        ),
      };
    });
    return { label, slots, earned: slots.filter((b) => b.earned).length };
  }
  const first = league('Act 1 · Unova', ACT_ONE_BADGES, masks?.bw1BadgeMask);
  const second = league(
    trilogy ? 'Act 2 · Unova' : 'Unova',
    GYM_BADGES.filter((b) => b.region === 'Unova'),
    masks?.unovaBadgeMask,
    data.unovaBadgeSlugs,
  );
  const third = league(
    trilogy ? 'Act 3 · Johto' : 'Johto',
    GYM_BADGES.filter((b) => b.region === 'Johto'),
    masks?.johtoBadgeMask,
    data.johtoBadgeSlugs,
  );
  const leagues = trilogy ? [first, second, third] : [second, third];
  return {
    leagues,
    first,
    earned: leagues.reduce((sum, l) => sum + l.earned, 0),
    total: leagues.reduce((sum, l) => sum + l.slots.length, 0),
  };
}

export function badgeCaseHtml({ leagues, earned, total }: ReturnType<typeof badgeProgress>) {
  const rows = leagues
    .map(({ label, slots, earned: count }) => {
      const buttons = slots
        .map(
          (b) =>
            `<button type="button" class="tbc-slot min-w-0${b.earned ? ' earned' : ''}" data-guide-jump="${esc(b.anchor ?? 'boss-' + b.boss)}" title="${esc(b.name)} · ${esc(b.leader)}${b.gym ? ' (' + esc(b.gym) + ')' : ''}${b.earned ? ' · Obtained' : ''}">${badgeArt(b, 'case')}<span class="tbc-nm">${esc(b.name.replace(' Badge', ''))}</span><span class="tbc-ldr">${esc(b.leader)}</span></button>`,
        )
        .join('');
      return `<div class="tbc-reg-lbl">${label} League Badges (${count}/${slots.length})</div><div class="tbc-grid">${buttons}</div>`;
    })
    .join('');
  return `<div class="trk-badge-case"><div class="tbc-hdr"><b>🏅 ${total}-Badge Case</b><span>${earned} / ${total} Obtained</span></div>${rows}</div>`;
}

export function badgeBar(
  doc: Document,
  slug: string,
  leader: string,
  rewardHtml: string,
  existing: HTMLElement | null,
  earned: boolean,
) {
  const badge = ACT_ONE_BADGES.find((b) => b.boss === slug) ?? GYM_BADGES.find((b) => b.boss === slug);
  if (!badge) {
    return existing;
  }
  const bar = existing ?? doc.createElement('div');
  bar.className = 'badge-obtain-bar';
  bar.dataset['badgeBoss'] = badge.boss;
  const kicker = [badge.region, badge.num ? 'Gym #' + badge.num : '', badge.gym ?? leader].filter(Boolean).join(' · ');
  const prefix = esc(badge.name) + ' · ';
  const sub =
    existing?.querySelector('.bo-sub')?.innerHTML ??
    (rewardHtml.startsWith(prefix) ? rewardHtml.slice(prefix.length) : rewardHtml);
  bar.innerHTML = `<div class="bo-art-slot">${badgeArt(badge, 'card')}</div><div class="bo-info"><div class="bo-kicker">${esc(kicker)}</div><div class="bo-title">${esc(badge.name)}</div><div class="bo-sub">${sub}</div></div><button type="button" class="bo-claim-btn" onclick="toggleBossBadge('${esc(badge.boss)}')"></button>`;
  setBadgeEarned(bar, earned);
  return bar;
}

export function setBadgeEarned(bar: HTMLElement, earned: boolean) {
  bar.classList.toggle('is-earned', earned);
  const button = bar.querySelector('.bo-claim-btn');
  if (button && button.getAttribute('aria-pressed') !== String(earned)) {
    button.setAttribute('aria-pressed', String(earned));
    button.innerHTML = earned
      ? '<span class="ui-ic icon-[lucide--check]" aria-hidden="true"></span><span>Obtained</span>'
      : '<span>Mark Obtained</span>';
  }
}
