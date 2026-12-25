export interface ActThreeIndexItem {
  readonly id: string;
  readonly chNum: string;
  readonly code: string;
  readonly shortLabel: string;
  readonly title: string;
  readonly capLabel: string;
  readonly accent: string;
  readonly guidance: string;
}

export const ACT_THREE_CHAPTERS: ReadonlyArray<ActThreeIndexItem> = [
  {
    id: 'v3-a3-1',
    chNum: '01',
    code: 'III-01',
    shortLabel: 'J1',
    title: 'Aspertia & Nuvema Lead',
    capLabel: 'Cap 18',
    accent: '#10b981',
    guidance:
      'Pick Grookey, Fennekin, or Popplio at Lv 5, visit Hilbert’s Mom in Nuvema Town, and sail from Castelia Pier with N.',
  },
  {
    id: 'v3-a3-2',
    chNum: '02',
    code: 'III-02',
    shortLabel: 'J2',
    title: 'Cianwood & Chuck',
    capLabel: 'Cap 24',
    accent: '#ea580c',
    guidance:
      'Cross from Olivine Harbor to Cianwood City, meet Colress on the beach, and defeat Chuck to restore HM02 Fly.',
  },
  {
    id: 'v3-a3-3',
    chNum: '03',
    code: 'III-03',
    shortLabel: 'J3',
    title: 'Olivine & Jasmine',
    capLabel: 'Cap 29',
    accent: '#64748b',
    guidance:
      'Deliver the SecretPotion at Glitter Lighthouse, defeat Jasmine, and spot N heading north in Olivine Plaza.',
  },
  {
    id: 'v3-a3-4',
    chNum: '04',
    code: 'III-04',
    shortLabel: 'J4',
    title: 'Ecruteak & Morty',
    capLabel: 'Cap 34',
    accent: '#7c3aed',
    guidance: 'Rendezvous with N inside Burned Tower 1F and defeat Morty for the Fog Badge to restore HM03 Surf.',
  },
  {
    id: 'v3-a3-5',
    chNum: '05',
    code: 'III-05',
    shortLabel: 'J5',
    title: 'Violet & Falkner',
    capLabel: 'Cap 39',
    accent: '#0284c7',
    guidance: 'Meet N outside Sprout Tower, beat Silver #1 on 3F, and defeat Falkner to restore HM04 Strength.',
  },
  {
    id: 'v3-a3-6',
    chNum: '06',
    code: 'III-06',
    shortLabel: 'J6',
    title: 'Azalea & Bugsy',
    capLabel: 'Cap 44',
    accent: '#16a34a',
    guidance:
      'Disrupt the Neo Plasma and Rocket handoff at Slowpoke Well, visit Kurt and Ilex Shrine, and beat Bugsy to restore HM01 Cut.',
  },
  {
    id: 'v3-a3-7',
    chNum: '07',
    code: 'III-07',
    shortLabel: 'J7',
    title: 'Goldenrod & Whitney',
    capLabel: 'Cap 49',
    accent: '#ec4899',
    guidance:
      'Cut through Ilex Forest into Goldenrod City, defeat Whitney, and meet Colress and N atop Radio Tower 6F.',
  },
  {
    id: 'v3-a3-8',
    chNum: '08',
    code: 'III-08',
    shortLabel: 'J8',
    title: 'Mahogany & Pryce',
    capLabel: 'Cap 54',
    accent: '#06b6d4',
    guidance:
      'Clear Rocket patrols in Mahogany Town, witness N and Silver at Lake of Rage, defeat Pryce, and cross Ice Path 1F.',
  },
  {
    id: 'v3-a3-9',
    chNum: '09',
    code: 'III-09',
    shortLabel: 'J9',
    title: 'Clair, Dragon’s Den & Convergence',
    capLabel: 'Cap 59/62',
    accent: '#4f46e5',
    guidance:
      'Defeat Proton and Clair, reunite with Hilbert in Dragon’s Den, win the Ilex Forest Siege, and complete Return #1 and Return #2.',
  },
];
