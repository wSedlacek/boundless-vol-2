import { getNavigator } from '$lib/router';
import type { Hooks } from 'sv-router';
import { DEFAULT_REF_PAGE_ID, REF_PAGE_BY_ID, pathForRefPage } from '$lib/page-routes';

export default {
  beforeLoad({ pathname, params }) {
    const navigate = getNavigator();
    const parts = pathname.split('/').filter(Boolean);
    // Typed navigate wants a known route literal; pathForRefPage always yields a real /ref/* page.
    const toDefault = pathForRefPage(DEFAULT_REF_PAGE_ID) as '/ref/controls-options';
    const page = parts[1] || params['page'];
    if (parts.length === 1 || (page && !REF_PAGE_BY_ID[page])) {
      // oxlint-disable-next-line typescript/only-throw-error -- sv-router catches thrown Navigation objects to cancel the current route.
      throw navigate(toDefault, { replace: true, scrollToTop: false });
    }
  },
} satisfies Hooks;
