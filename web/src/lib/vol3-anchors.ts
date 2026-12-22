export function stageAnchorId(code: string) {
  return 'v3-stage-' + code.replace(/^STAGE /, '').replaceAll('.', '-');
}

export function trainerAnchorId(section: string, tid: number) {
  return `${section}-tr-${tid}`;
}

export function routeAnchorId(name: string) {
  return `vol3-route-${encodeURIComponent(name)}`;
}
export function bossAnchorId(name: string) {
  return `vol3-boss-${encodeURIComponent(name)}`;
}
export function staticAnchorId(species: string) {
  return `vol3-static-${encodeURIComponent(species)}`;
}

export function backtrackAnchor(phase: string, route: string, method?: string): string {
  return `vol3-bt-${phase}-${encodeURIComponent(route)}` + (method ? '-' + encodeURIComponent(method) : '');
}
