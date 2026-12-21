import { t } from '../i18n';
import type { Vol3StaticItem } from '../vol3-walkthrough';

export function staticUnlock(st: Vol3StaticItem) {
  return st.requiresBw1Clear ? t('vol3.bw1PostgameTag') : t('vol3.bw1StoryBadgeTag') + ' ' + st.minBadges + '+)';
}
