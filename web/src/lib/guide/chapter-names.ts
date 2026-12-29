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
  'v3-a3-1': 'Aspertia & Nuvema Lead',
  'v3-a3-2': 'Ecruteak & Morty',
  'v3-a3-3': 'Cianwood & Chuck',
  'v3-a3-4': 'Olivine & Jasmine',
  'v3-a3-5': 'Violet & Falkner',
  'v3-a3-6': 'Azalea & Bugsy',
  'v3-a3-7': 'Goldenrod & Whitney',
  'v3-a3-8': 'Mahogany & Pryce',
  'v3-a3-9': 'Clair, Dragon’s Den & the Siege',
  'v3-a3-10': 'Ho-Oh, Kanto & the Returns',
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
  'v3-kanto-1': 'Pallet, Pewter & Cerulean',
  'v3-kanto-2': 'Vermilion, Rock Tunnel & Celadon',
  'v3-kanto-3': 'Silence Bridge, Fuchsia & Saffron',
  'v3-kanto-4': 'Seafoam, Blue & Cerulean Cave',
  'boss-red': 'Mt. Silver & Red',
  'v3-sinnoh-1': 'Twinleaf, Lake Verity & Roark',
  'v3-sinnoh-2': 'Valley Windworks & Gardenia',
  'v3-sinnoh-3': 'Cycling Road & Fantina',
  'v3-sinnoh-4': 'Solaceon, Veilstone & Maylene',
  'v3-sinnoh-5': 'Great Marsh & Crasher Wake',
  'v3-sinnoh-6': 'Celestic, Iron Island & Byron',
  'v3-sinnoh-7': 'Lake Crisis, Route 217 & Candice',
  'v3-sinnoh-8': 'Spear Pillar & Distortion World',
  'v3-sinnoh-9': 'Volkner & Sinnoh Pokémon League',
  'v3-sinnoh-10': 'Battle Frontier, Stark Mtn. & Legends',
} as const;

const trilogyChapterNames: Readonly<Partial<Record<keyof typeof chapterNames, string>>> = {
  'ch-9': 'Giant Chasm & the Fracture',
  'boss-shauntal': 'Victory Road & the League',
};

const postgameChips: Readonly<Record<string, string>> = {
  'boss-shauntal': 'Unova E4',
  'unova-backtracking': 'Unova Paths',
  'ch-10': 'Unova II',
  'v3-ch-9': 'Unova I',
  'ch-13': 'Indigo',
  'boss-red': 'Mt. Silver',
};

export function chapterName(id: string, trilogy = false) {
  if (!Object.hasOwn(chapterNames, id)) {
    return undefined;
  }
  const key = id as keyof typeof chapterNames;
  return trilogy ? (trilogyChapterNames[key] ?? chapterNames[key]) : chapterNames[key];
}

export function isPostgame(id: string) {
  return (
    id === 'boss-shauntal' ||
    id === 'unova-backtracking' ||
    id === 'ch-10' ||
    id === 'v3-ch-9' ||
    id.startsWith('v3-kanto-') ||
    id === 'ch-13' ||
    id === 'boss-red' ||
    id.startsWith('v3-sinnoh-')
  );
}

export function chapterAct(id: string) {
  if (id.startsWith('v3-kanto-')) {
    return 'K';
  }
  if (id.startsWith('v3-sinnoh-')) {
    return 'S';
  }
  if (id.startsWith('v3-ch-')) {
    return 'I';
  }
  if (id.startsWith('v3-a3-')) {
    return 'III';
  }
  return /^ch-1[123]$|^boss-red$/u.test(id) ? 'III' : 'II';
}

export function chapterNumber(id: string) {
  return /^(?:v3-ch-|v3-a3-|v3-kanto-|v3-sinnoh-|ch-)(\d+)$/u.exec(id)?.[1]?.padStart(2, '0');
}

export function chapterChip(id: string, trilogy: boolean) {
  const pgChip = postgameChips[id];
  if (trilogy && pgChip) {
    return pgChip;
  }
  const number = chapterNumber(id);
  if (!number) {
    return 'Index';
  }
  return trilogy ? chapterAct(id) + '-' + number : 'Ch. ' + number;
}

export function chapterCaption(id: string, trilogy: boolean, level: string) {
  const number = chapterNumber(id);
  const prefix =
    trilogy && id.startsWith('v3-kanto-')
      ? 'Kanto'
      : trilogy && id.startsWith('v3-sinnoh-')
        ? 'Sinnoh'
        : trilogy && isPostgame(id)
          ? 'Post Game'
          : trilogy
            ? 'Act ' + chapterAct(id)
            : '';
  const heading = [prefix, number ? 'Ch. ' + number : '', chapterName(id, trilogy)].filter(Boolean).join(' · ');
  return level ? heading + ' (' + level.replace(/^Cap Lv /u, 'Cap ') + ')' : heading;
}
