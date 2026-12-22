import type { Hooks } from 'sv-router';
import { deliverRoute } from '$lib/route-bridge';
import { currentRoute, isProgrammaticNav } from '$lib/router';

export default {
  afterLoad() {
    const { pathname, search, hash } = location;
    if (!isProgrammaticNav(pathname + search + hash)) {
      deliverRoute(currentRoute());
    }
  },
} satisfies Hooks;
