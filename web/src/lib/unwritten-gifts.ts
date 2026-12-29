import type { GuideWindow } from './guide/engine-context';
import { parseCard } from './guide/engine-renderers';
import { t } from './i18n';
import { esc } from './text-utils';

export const loadGiftCards = () => import('./unwritten-gifts.json');

export async function loadGiftCard(id: string) {
  const { default: cards } = await loadGiftCards();
  const html = cards[id as keyof typeof cards];
  if (!html) {
    return null;
  }
  const localized = html.replaceAll(/unwritten\.(?:starter\.[a-z]+|bw1StoryBadgeTag)/gu, (key) => esc(t(key)));
  return parseCard(localized).querySelector<HTMLElement>('article.gift-page');
}

export function mountGiftCard(host: HTMLElement, card: HTMLElement) {
  host.replaceChildren(card);
  (window as GuideWindow).mountGuideCard?.(host);
}
