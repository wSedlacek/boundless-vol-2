import type { Hooks } from 'sv-router';
import { deliverRoute } from '$lib/route-bridge';
import { isProgrammaticNav, parseLocation } from '$lib/router';

export default {
  afterLoad({ pathname, hash }) {
    // setGuideView → writeRoute already applied the view; only react to browser / <a> nav.
    if (isProgrammaticNav()) {
      return;
    }

    deliverRoute(
      parseLocation({
        pathname,
        hash: hash || '',
        search: typeof location === 'undefined' ? '' : location.search,
      }),
      { fromPop: true },
    );
  },
} satisfies Hooks;
