import type { GuideRoute } from './router';

export type RouteHandler = (route: GuideRoute, meta: { fromPop: boolean }) => void;

let handler: RouteHandler | null = null;
let pending: { route: GuideRoute; meta: { fromPop: boolean } } | null = null;

/** Register the guide-engine applicator. Flushes any route that arrived before mount. */
export function registerRouteHandler(fn: RouteHandler): boolean {
  handler = fn;

  if (pending) {
    const next = pending;
    pending = null;
    fn(next.route, next.meta);
    return true;
  }
  return false;
}

export function unregisterRouteHandler(fn?: RouteHandler): void {
  if (!fn || handler === fn) {
    handler = null;
  }
}

/** Deliver a pathname change from sv-router hooks (or the initial boot apply). */
export function deliverRoute(route: GuideRoute, meta: { fromPop: boolean } = { fromPop: true }): void {
  if (handler) {
    handler(route, meta);
  } else {
    pending = { route, meta };
  }
}
