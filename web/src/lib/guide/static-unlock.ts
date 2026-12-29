import { t } from '../i18n';
import type { UnwrittenStaticItem } from '../unwritten-walkthrough';

export function staticUnlock(st: UnwrittenStaticItem) {
  return st.requiresBw1Clear
    ? t('unwritten.bw1PostgameTag')
    : t('unwritten.bw1StoryBadgeTag') + ' ' + st.minBadges + '+)';
}
