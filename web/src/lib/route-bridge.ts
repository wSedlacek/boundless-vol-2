import type { GuideRoute } from './router';

type RouteHandler = (route: GuideRoute, meta: { fromPop: boolean }) => void;

let handler: RouteHandler | null = null;

export function registerRouteHandler(fn: RouteHandler): void {
  handler = fn;
}

export function unregisterRouteHandler(): void {
  handler = null;
}

export function deliverRoute(route: GuideRoute): void {
  handler?.(route, { fromPop: true });
}
