export const chapterNames = {
  'v3-ch-1': 'Striaton & the Trio',
  'v3-ch-2': 'Nacrene & Lenora',
  'v3-ch-3': 'Castelia & Burgh',
  'v3-ch-4': 'Nimbasa & Elesa',
  'v3-ch-5': 'Driftveil & Clay',
  'v3-ch-6': 'Mistralton & Skyla',
  'v3-ch-7': 'Icirrus & Brycen',
  'v3-ch-8': 'Opelucid & N’s Castle',
  'v3-ch-9': 'Eastern Unova & Alder',
  'ch-1': 'Aspertia & Cheren',
  'ch-2': 'Virbank & Roxie',
  'ch-3': 'Castelia & Burgh',
  'ch-4': 'Nimbasa & Elesa',
  'ch-5': 'Driftveil & Clay',
  'ch-6': 'Mistralton & Skyla',
  'ch-7': 'Opelucid & Drayden',
  'ch-8': 'Humilau & Marlon',
  'ch-9': 'Victory Road & the League',
  'ch-10': 'Unova & the Rematches',
  'ch-11': 'West Johto & Morty',
  'ch-12': 'East Johto & Clair',
  'ch-13': 'Indigo Plateau & Lance',
  'boss-shauntal': 'Elite Four & Iris',
  'unova-backtracking': 'Unova & the Hidden Paths',
  'boss-red': 'Mt. Silver & Red',
} as const;

export function chapterName(id: string) {
  return Object.hasOwn(chapterNames, id) ? chapterNames[id as keyof typeof chapterNames] : undefined;
}

export function isPostgame(id: string) {
  return id === 'ch-10' || id === 'unova-backtracking' || id === 'v3-ch-9';
}

export function chapterAct(id: string) {
  if (id === 'v3-ch-9') {
    return 'III';
  }
  if (id.startsWith('v3-ch-')) {
    return 'I';
  }
  return /^ch-1[123]$|^boss-red$/u.test(id) ? 'III' : 'II';
}

export function chapterNumber(id: string) {
  return /^(?:v3-)?ch-(\d+)$/u.exec(id)?.[1]?.padStart(2, '0');
}

export function chapterChip(id: string, trilogy: boolean) {
  const number = chapterNumber(id);
  if (!number) {
    return 'Index';
  }
  if (trilogy && isPostgame(id)) {
    return 'Postgame';
  }
  return trilogy ? chapterAct(id) + '-' + number : 'Ch. ' + number;
}

export function chapterCaption(id: string, trilogy: boolean, level: string) {
  const number = chapterNumber(id);
  const prefix = trilogy && isPostgame(id) ? 'Postgame' : trilogy ? 'Act ' + chapterAct(id) : '';
  const heading = [prefix, number ? 'Ch. ' + number : '', chapterName(id)].filter(Boolean).join(' · ');
  return level ? heading + ' (' + level.replace(/^Cap Lv /u, 'Cap ') + ')' : heading;
}
