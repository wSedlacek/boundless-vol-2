export function stageAnchorId(code: string) {
  return 'v3-stage-' + code.replace(/^STAGE /, '').replaceAll('.', '-');
}

export function trainerAnchorId(section: string, tid: number) {
  return `${section}-tr-${tid}`;
}

export function routeAnchorId(name: string) {
  return `unwritten-route-${encodeURIComponent(name)}`;
}
export function bossAnchorId(name: string) {
  return `unwritten-boss-${encodeURIComponent(name)}`;
}
export function staticAnchorId(species: string) {
  return `unwritten-static-${encodeURIComponent(species)}`;
}

export function backtrackAnchor(phase: string, route: string, method?: string): string {
  return `unwritten-bt-${phase}-${encodeURIComponent(route)}` + (method ? '-' + encodeURIComponent(method) : '');
}
