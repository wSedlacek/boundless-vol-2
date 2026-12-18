import { getNavigator } from '$lib/router';
import type { Hooks } from 'sv-router';
import { TOOL_PAGE_BY_ID } from '$lib/page-routes';

export default {
  async beforeLoad({ pathname }) {
    const parts = pathname.split('/').filter(Boolean);

    // /tools is the All Tools index  -  keep it.
    if (parts.length === 1) {
      return;
    }

    const id = parts[1];

    if (id && !TOOL_PAGE_BY_ID[id]) {
      const navigate = getNavigator();
      await navigate('/tools', { replace: true, scrollToTop: false });
    }
  },
} satisfies Hooks;
