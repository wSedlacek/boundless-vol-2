import { esc } from '../assets';
import type { MapMeta, TrainerRec } from '../types';
import type { GuideMapMeta, GuideMapPin } from './engine-context';

export type GymRouteTone = 'gold' | 'cyan' | 'emerald' | 'rose' | 'violet';
export type GymNodeKind = 'dock' | 'switch' | 'shelter' | 'warp' | 'block' | 'start' | 'goal';

export interface GymOverlayNode {
  readonly id: string;
  readonly label: string;
  readonly x: number;
  readonly y: number;
  readonly kind: GymNodeKind;
  readonly tone: GymRouteTone;
  readonly group: string;
  readonly title: string;
}

export interface GymOverlayEdge {
  readonly id: string;
  readonly group: string;
  readonly label: string;
  readonly detail: string;
  readonly tone: GymRouteTone;
  readonly points: ReadonlyArray<readonly [number, number]>;
  readonly curved?: number;
  readonly dashed?: boolean;
  readonly bidirectional?: boolean;
  readonly optional?: boolean;
}

export interface GymOverlaySpec {
  readonly zid: number | string;
  readonly badge: string;
  readonly summary: string;
  readonly nodes: ReadonlyArray<GymOverlayNode>;
  readonly edges: ReadonlyArray<GymOverlayEdge>;
}

const TONE_HEX: Readonly<Record<GymRouteTone, string>> = {
  gold: '#fbbf24',
  cyan: '#38bdf8',
  emerald: '#34d399',
  rose: '#fb7185',
  violet: '#a78bfa',
};

const TONE_TEXT: Readonly<Record<GymRouteTone, string>> = {
  gold: '#fbbf24',
  cyan: '#bae6fd',
  emerald: '#a7f3d0',
  rose: '#fecaca',
  violet: '#ddd6fe',
};

/**
 * Lobby zone ID · actual playable Gym Arena zone ID for gyms whose main arena
 * sits behind a script elevator rather than a standard door warp.
 */
export const GYM_PRIMARY_ZONE: Readonly<Record<number, number>> = {
  98: 97,
  1110: 1111,
};

/** Reverse lookup so navigating to the arena scrolls to the chapter slot anchor. */
export const GYM_ANCHOR_ZONE: Readonly<Record<number, number>> = {
  97: 98,
  1111: 1110,
};

const _TONE_LIST: readonly GymRouteTone[] = ['gold', 'cyan', 'emerald', 'rose', 'violet'];

export const GYM_OVERLAYS: Readonly<Record<string, GymOverlaySpec>> = {
  bw1_nimbasa_gym: {
    zid: 'bw1_nimbasa_gym',
    badge: 'Coaster route',
    summary: 'Follow rides 1–4 to Elesa. Select a ride to highlight its path. The dashed line takes you back.',
    edges: [
      {
        id: 'blue',
        group: '1',
        label: 'Ride 1',
        detail: 'Board on the right at the entrance. Ride to the middle platform.',
        tone: 'cyan',
        points: [
          [23.7, 81.3],
          [36.7, 81.3],
        ],
        curved: -16,
      },
      {
        id: 'blue-switch',
        group: '2',
        label: 'Ride 2',
        detail: 'Press the blue switch. Board again at the same gate to reach the left platform.',
        tone: 'cyan',
        points: [
          [36.7, 81.3],
          [26.6, 55.9],
        ],
        curved: 18,
      },
      {
        id: 'yellow',
        group: '3',
        label: 'Ride 3',
        detail: 'Walk north, press the yellow switch and take the upper car to the bottom right.',
        tone: 'gold',
        points: [
          [26.6, 30.8],
          [67.8, 83.4],
        ],
        curved: -24,
      },
      {
        id: 'purple',
        group: '4',
        label: 'Ride 4',
        detail: 'Press the purple switch. Take the right car up to Elesa.',
        tone: 'violet',
        points: [
          [80.7, 83.4],
          [56.2, 16.2],
        ],
        curved: 42,
      },
      {
        id: 'return',
        group: 'R',
        label: 'Return',
        detail: 'Press the red switch to Elesa’s left and ride back to the entrance.',
        tone: 'rose',
        points: [
          [36.7, 16.2],
          [9, 81.3],
        ],
        curved: 96,
        dashed: true,
      },
    ],
    nodes: [
      {
        id: 'start',
        label: '1',
        x: 23.7,
        y: 81.3,
        kind: 'start',
        tone: 'cyan',
        group: '1',
        title: 'Ride 1 · Right entrance gate',
      },
      {
        id: 'middle',
        label: '2',
        x: 36.7,
        y: 81.3,
        kind: 'dock',
        tone: 'cyan',
        group: '2',
        title: 'Ride 2 · Board again here after the blue switch',
      },
      {
        id: 'upper',
        label: '3',
        x: 34.3,
        y: 37.5,
        kind: 'dock',
        tone: 'gold',
        group: '3',
        title: 'Ride 3 · Upper gate on the left platform',
      },
      {
        id: 'east',
        label: '4',
        x: 81.4,
        y: 67,
        kind: 'dock',
        tone: 'violet',
        group: '4',
        title: 'Ride 4 · Far right gate',
      },
      {
        id: 'exit',
        label: 'R',
        x: 36.7,
        y: 16.2,
        kind: 'dock',
        tone: 'rose',
        group: 'R',
        title: 'Optional return · Left gate by Elesa',
      },
    ],
  },
  // Old Nimbasa Gym (zid=585, 600x542): 9 coaster docks, 4 switches, 2 trainers
  585: {
    zid: 585,
    badge: 'COASTER TRACKS & SWITCHES',
    summary:
      'Board A1 (right car) · hit S1 · ride B1 · hit S2 (Rolan) · ride C1 · hit S3 (Colette) · ride D1 · Paralyze Heal · hit S4 · ride E1 to exit.',
    edges: [
      {
        id: 'c-a',
        group: 'a',
        label: 'A1  to A2',
        detail: 'Board right entrance car to L-platform, then hit S1',
        tone: 'gold',
        points: [
          [28.2, 77.5],
          [41.1, 77.5],
        ],
        curved: -18,
      },
      {
        id: 'c-b',
        group: 'b',
        label: 'B1  to B2',
        detail: 'After S1, ride same car up to C-platform, then hit S2 (Rolan)',
        tone: 'cyan',
        points: [
          [41.1, 77.5],
          [31.5, 56.1],
        ],
        curved: -14,
      },
      {
        id: 'c-c',
        group: 'c',
        label: 'C1  to C2',
        detail: 'After beating Rich Boy Rolan, ride north dock to SE platform, hit S3',
        tone: 'rose',
        points: [
          [31.5, 34.6],
          [71.8, 79.3],
        ],
        curved: 24,
      },
      {
        id: 'c-d',
        group: 'd',
        label: 'D1  to D2',
        detail: 'After beating Lady Colette, ride east dock to top platform (Paralyze Heal)',
        tone: 'emerald',
        points: [
          [84.7, 79.3],
          [60.5, 22.1],
        ],
        curved: 26,
      },
      {
        id: 'c-e',
        group: 'e',
        label: 'E1  to E2',
        detail: 'Hit S4 on top-left, then ride return coaster back to entrance exit',
        tone: 'violet',
        points: [
          [41.1, 22.1],
          [13.7, 77.5],
        ],
        curved: -28,
        dashed: true,
      },
    ],
    nodes: [
      {
        id: 'n-a1',
        label: 'A1',
        x: 28.2,
        y: 77.5,
        kind: 'dock',
        tone: 'gold',
        group: 'a',
        title: 'Start dock (board right car)',
      },
      {
        id: 'n-a2',
        label: 'A2',
        x: 41.1,
        y: 77.5,
        kind: 'dock',
        tone: 'gold',
        group: 'a',
        title: 'L-platform dock (re-board after S1 for B1 · B2)',
      },
      {
        id: 'n-s1',
        label: 'S1',
        x: 52.4,
        y: 67.7,
        kind: 'switch',
        tone: 'cyan',
        group: 'b',
        title: 'Switch 1: redirects L-platform car north to B2',
      },
      {
        id: 'n-b2',
        label: 'B2',
        x: 31.5,
        y: 56.1,
        kind: 'dock',
        tone: 'cyan',
        group: 'b',
        title: 'C-platform south dock (walk north to S2)',
      },
      {
        id: 'n-s2',
        label: 'S2',
        x: 26.6,
        y: 37.3,
        kind: 'switch',
        tone: 'rose',
        group: 'c',
        title: 'Switch 2: summons Rich Boy Rolan at C1',
      },
      {
        id: 'n-c1',
        label: 'C1',
        x: 31.5,
        y: 34.6,
        kind: 'dock',
        tone: 'rose',
        group: 'c',
        title: 'C-platform north dock (board after Rolan)',
      },
      {
        id: 'n-c2',
        label: 'C2',
        x: 71.8,
        y: 79.3,
        kind: 'dock',
        tone: 'rose',
        group: 'c',
        title: 'SE platform west dock (walk east to S3)',
      },
      {
        id: 'n-s3',
        label: 'S3',
        x: 79.8,
        y: 82.0,
        kind: 'switch',
        tone: 'emerald',
        group: 'd',
        title: 'Switch 3: summons Lady Colette at D1',
      },
      {
        id: 'n-d1',
        label: 'D1',
        x: 84.7,
        y: 79.3,
        kind: 'dock',
        tone: 'emerald',
        group: 'd',
        title: 'SE platform east dock (board after Colette)',
      },
      {
        id: 'n-d2',
        label: 'D2',
        x: 60.5,
        y: 22.1,
        kind: 'dock',
        tone: 'emerald',
        group: 'd',
        title: 'Top platform east dock (Paralyze Heal ahead)',
      },
      {
        id: 'n-s4',
        label: 'S4',
        x: 46.0,
        y: 24.8,
        kind: 'switch',
        tone: 'violet',
        group: 'e',
        title: 'Switch 4: opens exit return track at E1',
      },
      {
        id: 'n-e1',
        label: 'E1',
        x: 41.1,
        y: 22.1,
        kind: 'dock',
        tone: 'violet',
        group: 'e',
        title: 'Top platform west dock (return to exit)',
      },
      {
        id: 'n-e2',
        label: 'E2',
        x: 13.7,
        y: 77.5,
        kind: 'dock',
        tone: 'violet',
        group: 'e',
        title: 'Entrance west return dock',
      },
    ],
  },

  // Driftveil Gym Underground Arena (zid=97, 425x620): 6x6 conveyor grid + 3 underpass tunnels
  97: {
    zid: 97,
    badge: 'CONVEYOR BELTS & UNDERPASSES',
    summary:
      'Optimal path (2 mandatory Workers): Start · N (Noel) · E · S (Lift) · E (Tavarius) · Underpass U1 · N · N · E · Underpass U2 · E · Underpass U3 · Clay.',
    edges: [
      {
        id: 'dv-1',
        group: 's1',
        label: '1. Entry Belts',
        detail: 'Start · N (Worker Noel) · E · S (Button) · E (Worker Tavarius)',
        tone: 'gold',
        points: [
          [10.31, 66.85],
          [10.31, 54.89],
          [26.16, 54.89],
          [26.16, 66.85],
          [42.02, 66.85],
        ],
      },
      {
        id: 'dv-u1',
        group: 'u1',
        label: '2. Underpass U1',
        detail: 'Pink tunnel skips Worker Niel (4,2) straight to center column',
        tone: 'cyan',
        points: [
          [42.02, 66.85],
          [42.02, 42.93],
        ],
        dashed: true,
      },
      {
        id: 'dv-2',
        group: 's2',
        label: '3. 4-Way Hub Climb',
        detail: 'Go N through the 4-way grey hub · N again · E',
        tone: 'gold',
        points: [
          [42.02, 42.93],
          [42.02, 30.98],
          [42.02, 19.02],
          [57.88, 19.02],
        ],
      },
      {
        id: 'dv-u2',
        group: 'u2',
        label: '4. Underpass U2',
        detail: 'Pink tunnel dives south underneath the crystal island',
        tone: 'cyan',
        points: [
          [57.88, 19.02],
          [57.88, 42.93],
        ],
        dashed: true,
      },
      {
        id: 'dv-3',
        group: 's3',
        label: '5. East Bridge',
        detail: 'Cross east to the final underpass launch pad',
        tone: 'gold',
        points: [
          [57.88, 42.93],
          [73.73, 42.93],
        ],
      },
      {
        id: 'dv-u3',
        group: 'u3',
        label: '6. Underpass U3',
        detail: 'Final pink tunnel launches straight onto Clay’s platform',
        tone: 'emerald',
        points: [
          [73.73, 42.93],
          [73.73, 19.02],
        ],
        dashed: true,
      },
    ],
    nodes: [
      {
        id: 'dv-st',
        label: 'ST',
        x: 10.31,
        y: 66.85,
        kind: 'start',
        tone: 'emerald',
        group: 's1',
        title: 'Start platform (north of Clyde)',
      },
      {
        id: 'dv-b1',
        label: 'SW',
        x: 26.16,
        y: 66.85,
        kind: 'switch',
        tone: 'gold',
        group: 's1',
        title: 'Spotlight button platform',
      },
      {
        id: 'dv-n-u1',
        label: 'U1',
        x: 42.02,
        y: 42.93,
        kind: 'dock',
        tone: 'cyan',
        group: 'u1',
        title: 'Underpass U1 landing (skips Worker Niel)',
      },
      {
        id: 'dv-hub',
        label: '4W',
        x: 42.02,
        y: 30.98,
        kind: 'dock',
        tone: 'gold',
        group: 's2',
        title: '4-way grey hub (continue straight north)',
      },
      {
        id: 'dv-n-u2',
        label: 'U2',
        x: 57.88,
        y: 42.93,
        kind: 'dock',
        tone: 'cyan',
        group: 'u2',
        title: 'Underpass U2 landing (go east)',
      },
      {
        id: 'dv-n-u3',
        label: 'U3',
        x: 73.73,
        y: 42.93,
        kind: 'dock',
        tone: 'emerald',
        group: 'u3',
        title: 'Underpass U3 launch pad · Clay',
      },
    ],
  },

  // Violet Gym 2F Sky-Walk (zid=1111, 386x515): S-bridge vs optional outer glass bypass
  1111: {
    zid: 1111,
    badge: 'SKY-WALK & GLASS BYPASS',
    summary:
      'Center wooden S-bridge passes Bird Keepers Abe & Rod; either outer glass walkway skips both trainers straight to Falkner.',
    edges: [
      {
        id: 'vg-main',
        group: 'main',
        label: 'Wooden S-Bridge',
        detail: 'Center catwalk past Bird Keeper Abe (T1) and Rod (T2) to Falkner',
        tone: 'gold',
        points: [
          [50.05, 76.0],
          [50.05, 65.5],
          [63.5, 65.5],
          [63.5, 58.0],
          [36.5, 58.0],
          [36.5, 50.0],
          [63.5, 50.0],
          [50.05, 50.0],
          [50.05, 36.0],
        ],
      },
      {
        id: 'vg-glass-w',
        group: 'bypass',
        label: 'Glass Bypass (W)',
        detail: 'Optional transparent west walkway skips both Bird Keepers',
        tone: 'cyan',
        points: [
          [50.05, 74.0],
          [21.45, 74.0],
          [21.45, 37.5],
          [35.0, 37.5],
        ],
        dashed: true,
        optional: true,
      },
      {
        id: 'vg-glass-e',
        group: 'bypass',
        label: 'Glass Bypass (E)',
        detail: 'Optional transparent east walkway skips both Bird Keepers',
        tone: 'cyan',
        points: [
          [50.05, 74.0],
          [78.65, 74.0],
          [78.65, 37.5],
          [65.0, 37.5],
        ],
        dashed: true,
        optional: true,
      },
    ],
    nodes: [
      {
        id: 'vg-lift',
        label: 'L',
        x: 50.05,
        y: 74.0,
        kind: 'start',
        tone: 'emerald',
        group: 'main',
        title: '2F Sky-Walk lift arrival',
      },
      {
        id: 'vg-bw',
        label: 'W',
        x: 21.45,
        y: 56.0,
        kind: 'dock',
        tone: 'cyan',
        group: 'bypass',
        title: 'West glass bypass (no trainers)',
      },
      {
        id: 'vg-be',
        label: 'E',
        x: 78.65,
        y: 56.0,
        kind: 'dock',
        tone: 'cyan',
        group: 'bypass',
        title: 'East glass bypass (no trainers)',
      },
    ],
  },

  // Nimbasa Gym (zid=63, 273x620): linear runway gauntlet
  63: {
    zid: 63,
    badge: 'NEON RUNWAY GAUNTLET',
    summary:
      'Straight runway: defeat all 3 Beauty models sequentially (Nikola · Fleming · Ampere) to light the main stage for Elesa.',
    edges: [
      {
        id: 'ng-run',
        group: 'runway',
        label: 'Catwalk Gauntlet',
        detail: 'Nikola (T1) · Fleming (T2) · Ampere (T3) · Elesa (T4)',
        tone: 'gold',
        points: [
          [50.0, 88.0],
          [50.0, 77.13],
          [50.0, 60.8],
          [50.0, 40.8],
          [50.0, 18.0],
        ],
      },
    ],
    nodes: [
      {
        id: 'ng-st',
        label: 'ST',
        x: 50.0,
        y: 88.0,
        kind: 'start',
        tone: 'emerald',
        group: 'runway',
        title: 'Runway entrance (talk to Clyde for Fresh Water)',
      },
    ],
  },

  // Mistralton Gym (zid=108, 323x600): exact ROM-BFS wind corridor + shelter alcoves
  108: {
    zid: 108,
    badge: 'WIND TUNNEL & SHELTERS',
    summary:
      'Wait out each wind blast tucked behind the green shelter walls, then sprint between gusts along the open grating to Skyla.',
    edges: [
      {
        id: 'mg-p1',
        group: 'p1',
        label: '1. South-East Loop',
        detail: 'Entrance · sprint east past Pilot Flynn (T1) to east grating',
        tone: 'gold',
        points: [
          [50.0, 79.9],
          [50.0, 67.5],
          [58.6, 67.5],
          [58.6, 62.9],
          [61.4, 62.9],
          [61.4, 59.8],
          [75.7, 59.8],
          [75.7, 47.5],
        ],
      },
      {
        id: 'mg-p2',
        group: 'p2',
        label: '2. West Switchback',
        detail: 'Cross center shelters · hug west wall past Winslow & Elron',
        tone: 'cyan',
        points: [
          [75.7, 47.5],
          [70.0, 47.5],
          [70.0, 53.7],
          [55.7, 53.7],
          [55.7, 56.8],
          [50.0, 56.8],
          [50.0, 58.3],
          [38.6, 58.3],
          [38.6, 66.0],
          [30.0, 66.0],
          [30.0, 69.1],
          [24.3, 69.1],
          [24.3, 59.8],
          [27.1, 59.8],
          [27.1, 49.1],
        ],
      },
      {
        id: 'mg-p3',
        group: 'p3',
        label: '3. Final Ascent',
        detail: 'Cross past Ewing & Chase · sprint north on east runway to Skyla',
        tone: 'emerald',
        points: [
          [27.1, 49.1],
          [41.4, 49.1],
          [41.4, 46.0],
          [55.7, 46.0],
          [55.7, 38.3],
          [61.4, 38.3],
          [61.4, 35.2],
          [75.7, 35.2],
          [75.7, 18.3],
          [50.0, 18.3],
        ],
      },
    ],
    nodes: [
      {
        id: 'mg-s1',
        label: 'S1',
        x: 32.0,
        y: 66.5,
        kind: 'shelter',
        tone: 'cyan',
        group: 'p2',
        title: 'SW shelter alcove behind green wall',
      },
      {
        id: 'mg-s2',
        label: 'S2',
        x: 42.5,
        y: 53.0,
        kind: 'shelter',
        tone: 'cyan',
        group: 'p2',
        title: 'Center-left shelter alcove',
      },
      {
        id: 'mg-s3',
        label: 'S3',
        x: 57.0,
        y: 54.0,
        kind: 'shelter',
        tone: 'gold',
        group: 'p1',
        title: 'Center-right shelter alcove',
      },
      {
        id: 'mg-s4',
        label: 'S4',
        x: 27.0,
        y: 41.5,
        kind: 'shelter',
        tone: 'emerald',
        group: 'p3',
        title: 'Mid-west shelter alcove',
      },
      {
        id: 'mg-s5',
        label: 'S5',
        x: 68.0,
        y: 41.5,
        kind: 'shelter',
        tone: 'emerald',
        group: 'p3',
        title: 'Mid-east shelter alcove',
      },
      {
        id: 'mg-s6',
        label: 'S6',
        x: 24.5,
        y: 27.5,
        kind: 'shelter',
        tone: 'emerald',
        group: 'p3',
        title: 'Top-west shelter alcove',
      },
    ],
  },

  // Opelucid Gym (zid=121, 327x600): dragon-head vertical elevation tiers
  121: {
    zid: 121,
    badge: 'DRAGON HEAD ELEVATORS',
    summary:
      'Step onto the blue dragon emblem to ride up. Defeating each Veteran rotates the dragon head to bridge the next elevation tier.',
    edges: [
      {
        id: 'og-1',
        group: 't1',
        label: '1. Entrance  to 1F Head',
        detail: 'Ride first dragon head to Veteran Lucius (T1)',
        tone: 'gold',
        points: [
          [51.0, 84.0],
          [51.4, 34.0],
        ],
      },
      {
        id: 'og-2l',
        group: 't2',
        label: '2A. West Dragon Branch',
        detail: 'Rotate head left · Veteran Rhona (T2) · Veteran Denae (T5) · Summit',
        tone: 'cyan',
        points: [
          [51.4, 31.3],
          [20.85, 16.0],
          [34.75, 10.5],
          [50.0, 9.5],
        ],
        curved: -10,
      },
      {
        id: 'og-2r',
        group: 't3',
        label: '2B. East Dragon Branch',
        detail: 'Rotate head right · Veteran Jerry (T3) · Veteran Ron (T4) · Summit',
        tone: 'rose',
        points: [
          [51.4, 31.3],
          [59.77, 16.0],
          [79.23, 10.5],
          [50.0, 9.5],
        ],
        curved: 10,
      },
    ],
    nodes: [
      {
        id: 'og-st',
        label: '1F',
        x: 51.0,
        y: 84.0,
        kind: 'start',
        tone: 'emerald',
        group: 't1',
        title: 'Dragon statue boarding point',
      },
      {
        id: 'og-2f',
        label: '2F',
        x: 51.4,
        y: 31.3,
        kind: 'dock',
        tone: 'gold',
        group: 't1',
        title: 'First dragon hub (Lucius · choose L or R branch)',
      },
    ],
  },

  // Humilau Gym (zid=473, 262x620): cardinal giant lily-pad drift routes
  473: {
    zid: 473,
    badge: 'GIANT LILY-PAD DRIFTS',
    summary:
      'Step onto a giant lily pad to drift straight across the pool until it docks. Cross the white arch bridge to reach the upper pool.',
    edges: [
      {
        id: 'hg-1',
        group: 'l1',
        label: '1. South Pool  to Center',
        detail: 'Drift north from entrance pier to center dock, then east to Melina’s island',
        tone: 'gold',
        points: [
          [51.3, 79.0],
          [46.0, 70.5],
          [61.8, 70.5],
          [61.8, 59.5],
          [77.6, 59.5],
        ],
      },
      {
        id: 'hg-2',
        group: 'l2',
        label: '2. Arch Bridge Cross',
        detail: 'Walk across the white arch bridge from east pier to west pier',
        tone: 'emerald',
        points: [
          [77.6, 52.0],
          [19.8, 52.0],
        ],
      },
      {
        id: 'hg-3',
        group: 'l3',
        label: '3. North-West Pads',
        detail: 'Drift east to Santino (T4) · north to upper-west dock · east to Enzio (T5)',
        tone: 'cyan',
        points: [
          [19.8, 46.1],
          [35.5, 46.1],
          [35.5, 39.5],
          [19.8, 39.5],
          [19.8, 30.0],
          [46.1, 30.0],
        ],
      },
      {
        id: 'hg-4',
        group: 'l4',
        label: '4. Final Pad  to Marlon',
        detail: 'Drift straight north from Enzio’s island onto Marlon’s main dock',
        tone: 'rose',
        points: [
          [46.1, 29.4],
          [53.9, 18.5],
        ],
      },
    ],
    nodes: [
      {
        id: 'hg-a',
        label: 'A',
        x: 51.3,
        y: 79.0,
        kind: 'start',
        tone: 'gold',
        group: 'l1',
        title: 'Entrance lily pad dock',
      },
      {
        id: 'hg-b',
        label: 'B',
        x: 77.6,
        y: 52.0,
        kind: 'dock',
        tone: 'emerald',
        group: 'l2',
        title: 'East arch bridge approach',
      },
      {
        id: 'hg-c',
        label: 'C',
        x: 19.8,
        y: 46.1,
        kind: 'dock',
        tone: 'cyan',
        group: 'l3',
        title: 'West upper pool launch dock',
      },
      {
        id: 'hg-d',
        label: 'D',
        x: 46.1,
        y: 29.4,
        kind: 'dock',
        tone: 'rose',
        group: 'l4',
        title: 'Final center island · Marlon',
      },
    ],
  },

  // Ecruteak Gym (zid=1098, 269x620): exact ROM safe invisible shadow-floor corridor
  1098: {
    zid: 1098,
    badge: 'SAFE SHADOW CORRIDOR',
    summary:
      'Stepping off this exact 1-tile bridge warps you back to the entrance. Defeating each Medium lights a candle along the path.',
    edges: [
      {
        id: 'eg-path',
        group: 'safe',
        label: 'Safe Floor Path',
        detail: 'Follow exact turns past Georgina · Grace · Edith · Martha · Morty',
        tone: 'violet',
        points: [
          [55.76, 85.83],
          [55.76, 65.83],
          [67.29, 65.83],
          [67.29, 52.5],
          [71.13, 52.5],
          [71.13, 49.16],
          [36.55, 49.16],
          [36.55, 39.17],
          [44.24, 39.17],
          [44.24, 34.17],
          [32.71, 34.17],
          [32.71, 14.17],
        ],
      },
    ],
    nodes: [
      {
        id: 'eg-st',
        label: 'ST',
        x: 55.76,
        y: 85.83,
        kind: 'start',
        tone: 'emerald',
        group: 'safe',
        title: 'Safe corridor start (center tile)',
      },
    ],
  },

  // Azalea Gym (zid=1126, 352x600): exact Amidakuji Spinarak rails + Red/Blue switches
  1126: {
    zid: 1126,
    badge: 'SPINARAK RAILS & SWITCHES',
    summary:
      '1) Ride West rail (A) to Center · 2) Ride Center rail (B) to Twins & flip Blue Lever · 3) Ride West back down (C) & flip Red Lever · 4) Ride West up (D) straight to Bugsy.',
    edges: [
      {
        id: 'az-a',
        group: 'a',
        label: '1. West Rail (A)',
        detail: 'Board lower-west Spinarak · arrives at Middle-Center (Bug Catcher Benny)',
        tone: 'gold',
        points: [
          [28.0, 77.5],
          [28.0, 74.0],
          [50.0, 74.0],
          [50.0, 68.0],
          [72.0, 70.0],
          [72.0, 63.0],
          [50.0, 63.0],
          [50.0, 59.5],
        ],
      },
      {
        id: 'az-b',
        group: 'b',
        label: '2. Center Rail (B)',
        detail: 'With Blue & Red ON, ride Middle-Center · Top-West (Twins), flip Blue Lever',
        tone: 'cyan',
        points: [
          [50.0, 44.5],
          [50.0, 39.5],
          [72.0, 39.5],
          [72.0, 33.5],
          [50.0, 35.5],
          [50.0, 30.5],
          [28.0, 30.5],
          [28.0, 27.0],
        ],
      },
      {
        id: 'az-c',
        group: 'c',
        label: '3. Return Down (C)',
        detail: 'Blue OFF: ride Top-West south · crosses Red + lower-left rung · Middle-West (Red Lever)',
        tone: 'rose',
        points: [
          [28.0, 27.0],
          [28.0, 30.5],
          [50.0, 30.5],
          [50.0, 37.5],
          [28.0, 35.5],
          [28.0, 44.5],
        ],
        dashed: true,
      },
      {
        id: 'az-d',
        group: 'd',
        label: '4. Final Climb (D)',
        detail: 'Blue & Red OFF: ride Middle-West north · straight up center lane to Bugsy',
        tone: 'emerald',
        points: [
          [28.0, 44.5],
          [28.0, 35.5],
          [50.0, 37.5],
          [50.0, 27.0],
        ],
      },
    ],
    nodes: [
      {
        id: 'az-n1',
        label: 'A1',
        x: 28.0,
        y: 77.5,
        kind: 'dock',
        tone: 'gold',
        group: 'a',
        title: 'Step 1: Board lower-west Spinarak',
      },
      {
        id: 'az-n2',
        label: 'B1',
        x: 50.0,
        y: 44.5,
        kind: 'dock',
        tone: 'cyan',
        group: 'b',
        title: 'Step 2: Board middle-center Spinarak',
      },
      {
        id: 'az-sb',
        label: 'SW-B',
        x: 31.5,
        y: 22.5,
        kind: 'switch',
        tone: 'cyan',
        group: 'c',
        title: 'Blue Switch: flip OFF after beating Twins',
      },
      {
        id: 'az-sr',
        label: 'SW-R',
        x: 23.5,
        y: 46.5,
        kind: 'switch',
        tone: 'rose',
        group: 'd',
        title: 'Red Switch: flip OFF, then board D1',
      },
      {
        id: 'az-d1',
        label: 'D1',
        x: 28.0,
        y: 44.5,
        kind: 'dock',
        tone: 'emerald',
        group: 'd',
        title: 'Step 4: Ride up straight to Bugsy',
      },
    ],
  },

  // Mahogany Gym 2F (zid=1163, 350x442): push left block right, slide east · north
  1163: {
    zid: 1163,
    badge: 'ICE BLOCK & SLIDE SOLUTION',
    summary:
      'Walk left past Diana · push Block B1 east against B2 · slide east to stop against B1 · slide north straight to the Arena door.',
    edges: [
      {
        id: 'm2-push',
        group: 'push',
        label: '1. Push Block B1 East',
        detail: 'From left landing, push ice block B1 east until it stops beside B2',
        tone: 'rose',
        points: [
          [48.0, 58.28],
          [55.2, 58.28],
        ],
        dashed: true,
      },
      {
        id: 'm2-slide',
        group: 'slide',
        label: '2. Slide East  to North',
        detail: 'Slide east into the moved B1 stopper, then slide north into Arena door',
        tone: 'cyan',
        points: [
          [34.0, 53.4],
          [49.94, 53.4],
          [49.94, 30.8],
        ],
      },
    ],
    nodes: [
      {
        id: 'm2-b1',
        label: 'B1',
        x: 44.68,
        y: 58.28,
        kind: 'block',
        tone: 'rose',
        group: 'push',
        title: 'Pushable Ice Block 1 (push east)',
      },
      {
        id: 'm2-b2',
        label: 'B2',
        x: 60.46,
        y: 58.28,
        kind: 'block',
        tone: 'gold',
        group: 'push',
        title: 'Ice Block 2 (acts as eastern stopper)',
      },
    ],
  },

  // Mahogany Gym Arena (zid=1164, 313x497): exact ROM-BFS zero-push ice-slide path
  1164: {
    zid: 1164,
    badge: 'EXACT ICE-SLIDE SOLUTION',
    summary:
      'No block pushes needed: step to center-right gap · Slide N · Slide E · step N · Slide W · Slide N straight to Pryce.',
    edges: [
      {
        id: 'm3-slide',
        group: 'slide',
        label: 'Optimal Ice Slide',
        detail: 'N (to block) · E (to wall) · step N · W (to block) · N to Pryce',
        tone: 'cyan',
        points: [
          [49.97, 79.59],
          [49.97, 75.89],
          [55.84, 75.89],
          [55.84, 64.79],
          [73.48, 64.79],
          [73.48, 61.09],
          [61.72, 61.09],
          [61.72, 42.58],
          [61.72, 30.0],
        ],
      },
    ],
    nodes: [
      {
        id: 'm3-st',
        label: 'ST',
        x: 49.97,
        y: 79.59,
        kind: 'start',
        tone: 'emerald',
        group: 'slide',
        title: 'Start from 2F stairs',
      },
      {
        id: 'm3-b',
        label: 'B',
        x: 55.84,
        y: 61.09,
        kind: 'block',
        tone: 'gold',
        group: 'slide',
        title: 'Center ice block (stops both north & west slides)',
      },
    ],
  },

  // Blackthorn Gym (zid=1172, 240x668): 3 lava rafts + 3 green warp-back return pads
  1172: {
    zid: 1172,
    badge: 'LAVA RAFTS & RETURN WARPS',
    summary:
      'Steer the 3 Dragon-Eye lava rafts across each magma channel (R1 · R2 · R3). Green pads W1/W2/W3 warp back to the entrance (W0).',
    edges: [
      {
        id: 'bt-r1',
        group: 'r1',
        label: 'Raft 1 (South)',
        detail: 'Steer N · W · N onto the west stone ledge (Paulo & Lola)',
        tone: 'gold',
        points: [
          [50.0, 81.5],
          [50.0, 77.5],
          [39.5, 77.5],
          [39.5, 69.5],
        ],
      },
      {
        id: 'bt-r2',
        group: 'r2',
        label: 'Raft 2 (Center)',
        detail: 'Steer N · E · N onto the east stone ledge (Cody & Fran)',
        tone: 'cyan',
        points: [
          [39.5, 62.5],
          [39.5, 55.5],
          [60.0, 55.5],
          [60.0, 50.0],
        ],
      },
      {
        id: 'bt-r3',
        group: 'r3',
        label: 'Raft 3 (North)',
        detail: 'Steer N · E · N · W · N around magma pillars to Clair',
        tone: 'rose',
        points: [
          [52.0, 39.5],
          [52.0, 31.5],
          [62.0, 31.5],
          [62.0, 22.0],
          [50.0, 22.0],
          [50.0, 17.5],
        ],
      },
    ],
    nodes: [
      {
        id: 'bt-r1n',
        label: 'R1',
        x: 50.0,
        y: 81.5,
        kind: 'dock',
        tone: 'gold',
        group: 'r1',
        title: 'Lava Raft 1 boarding dock',
      },
      {
        id: 'bt-r2n',
        label: 'R2',
        x: 39.5,
        y: 62.5,
        kind: 'dock',
        tone: 'cyan',
        group: 'r2',
        title: 'Lava Raft 2 boarding dock',
      },
      {
        id: 'bt-r3n',
        label: 'R3',
        x: 52.0,
        y: 39.5,
        kind: 'dock',
        tone: 'rose',
        group: 'r3',
        title: 'Lava Raft 3 boarding dock',
      },
      {
        id: 'bt-w0',
        label: 'W0',
        x: 36.0,
        y: 87.5,
        kind: 'warp',
        tone: 'emerald',
        group: 'warp',
        title: 'Return warp arrival pad (Entrance)',
      },
      {
        id: 'bt-w1',
        label: 'W1',
        x: 23.0,
        y: 67.0,
        kind: 'warp',
        tone: 'emerald',
        group: 'warp',
        title: 'Green Warp 1 · returns to W0 Entrance',
      },
      {
        id: 'bt-w2',
        label: 'W2',
        x: 77.0,
        y: 47.0,
        kind: 'warp',
        tone: 'emerald',
        group: 'warp',
        title: 'Green Warp 2 · returns to W0 Entrance',
      },
      {
        id: 'bt-w3',
        label: 'W3',
        x: 28.0,
        y: 15.8,
        kind: 'warp',
        tone: 'emerald',
        group: 'warp',
        title: 'Green Warp 3 (Clair) · returns to W0 Entrance',
      },
    ],
  },
};

export function hasGymOverlay(zid: number | string): boolean {
  return Object.hasOwn(GYM_OVERLAYS, zid);
}

function _trainerPinFromRec(
  tid: number,
  code: string,
  x: number,
  y: number,
  dir: string,
  fallbackName: string,
  trainers: Record<string, TrainerRec>,
): GuideMapPin {
  const rec = trainers[String(tid)];
  const name = rec?.n || fallbackName;
  const fmt = rec?.f || 'SINGLE';
  const count = rec?.k?.length ?? 0;
  const team = count > 0 ? `${count} Pokémon` : '';
  return {
    k: 'trainer',
    c: code,
    x,
    y,
    l: name,
    d: dir,
    f: fmt,
    t: team,
    id: tid,
  };
}

let _gymMetaPatched = false;

/**
 * Hydrate MAPS_META with newly rendered gym arena sub-floors (Driftveil 97, Violet 1111)
 * and missing script/trigger-spawned gym trainers (Old Nimbasa 585, Nimbasa 63, Opelucid 121).
 */
export function patchGymMapsMeta(mapsMeta: Record<string, MapMeta>, trainers: Record<string, TrainerRec>): void {
  if (_gymMetaPatched) {
    return;
  }
  _gymMetaPatched = true;

  // 1. Old Nimbasa Gym (585): add script-spawned coaster trainers Rolan (621) & Colette (148)
  const m585 = mapsMeta['585'] as GuideMapMeta | undefined;
  if (m585 && Array.isArray(m585.p)) {
    const has621 = m585.p.some((p) => p.k === 'trainer' && Number(p.id) === 621);
    const has148 = m585.p.some((p) => p.k === 'trainer' && Number(p.id) === 148);
    if (!has621) {
      m585.p.push(_trainerPinFromRec(621, 'T1', 31.45, 31.96, 'South', 'Rich Boy Rolan', trainers));
    }
    if (!has148) {
      m585.p.push(_trainerPinFromRec(148, 'T2', 84.68, 76.6, 'South', 'Lady Colette', trainers));
    }
  }

  // 2. Nimbasa Gym (63): upgrade runway event pins (E1/E2/E3) into interactive Trainer pins
  const m63 = mapsMeta['63'] as GuideMapMeta | undefined;
  if (m63 && Array.isArray(m63.p)) {
    const hasRunwayTrainers = m63.p.some((p) => p.k === 'trainer' && Number(p.id) === 207);
    if (!hasRunwayTrainers) {
      const nextPins: GuideMapPin[] = [];
      for (const pin of m63.p) {
        const lbl = pin.l || '';
        if (pin.k === 'event' && lbl.includes('Beauty Nikola')) {
          nextPins.push(_trainerPinFromRec(207, 'T1', pin.x, pin.y, 'South', 'Beauty Nikola', trainers));
        } else if (pin.k === 'event' && lbl.includes('Beauty Fleming')) {
          nextPins.push(_trainerPinFromRec(208, 'T2', pin.x, pin.y, 'South', 'Beauty Fleming', trainers));
        } else if (pin.k === 'event' && lbl.includes('Beauty Amp')) {
          nextPins.push(_trainerPinFromRec(209, 'T3', pin.x, pin.y, 'South', 'Beauty Ampère', trainers));
        } else if (pin.k === 'trainer' && Number(pin.id) === 153) {
          nextPins.push({ ...pin, c: 'T4' });
        } else {
          nextPins.push(pin);
        }
      }
      m63.p = nextPins;
    }
  }

  // 3. Opelucid Gym (121): add summit Gym Leader Drayden (159) whose gy=960 clipped above top edge
  const m121 = mapsMeta['121'] as GuideMapMeta | undefined;
  if (m121 && Array.isArray(m121.p)) {
    const has159 = m121.p.some((p) => p.k === 'trainer' && Number(p.id) === 159);
    if (!has159) {
      m121.p.push(_trainerPinFromRec(159, 'T6', 50.0, 9.5, 'South', 'Drayden', trainers));
    }
  }

  // 4. Driftveil Gym Underground Arena (97) + Lobby (98) floor tabs
  const m98 = mapsMeta['98'] as GuideMapMeta | undefined;
  if (m98 && !mapsMeta['97']) {
    const floors = [
      { z: 98, l: 'Lobby' },
      { z: 97, l: 'Underground' },
    ];
    mapsMeta['97'] = {
      t: 'Driftveil Gym (Clay)',
      s: 'Underground Conveyor Arena',
      w: 425,
      h: 620,
      e: -1,
      int: 1,
      pz: 96,
      pt: 'Driftveil City',
      ba: 'boss-clay',
      fl: floors,
      p: [
        _trainerPinFromRec(324, 'T1', 7.14, 54.89, 'East', 'Worker Noel', trainers),
        _trainerPinFromRec(323, 'T2', 42.02, 67.93, 'North', 'Worker Tavarius', trainers),
        _trainerPinFromRec(322, 'T3', 38.85, 54.89, 'East', 'Worker Niel', trainers),
        _trainerPinFromRec(320, 'T4', 10.31, 44.02, 'North', 'Worker Pasqual', trainers),
        _trainerPinFromRec(319, 'T5', 42.02, 5.98, 'South', 'Worker Maynard', trainers),
        _trainerPinFromRec(325, 'T6', 92.76, 7.07, 'West', 'Worker Friedrich', trainers),
        _trainerPinFromRec(321, 'T7', 89.59, 17.93, 'South', 'Worker Tibor', trainers),
        _trainerPinFromRec(158, 'T8', 73.73, 17.93, 'South', 'Clay', trainers),
        { k: 'item', c: '1', x: 18.24, y: 77.39, l: 'Fresh Water (NPC)', it: 'Fresh Water' },
        { k: 'interior', c: 'B1', x: 18.24, y: 92.93, l: 'Lobby (Lift)', iz: 98 },
      ],
    };
    m98.t = 'Driftveil Gym (Lobby)';
    m98.fl = floors;
    delete m98.ba;
    if (!m98.p.some((p) => p.k === 'interior' && Number(p.iz) === 97)) {
      m98.p.push({ k: 'interior', c: 'B1', x: 50.0, y: 34.0, l: 'Underground Arena (Lift)', iz: 97 });
    }
    const m96 = mapsMeta['96'] as GuideMapMeta | undefined;
    if (m96?.p) {
      for (const pin of m96.p) {
        if (pin.k === 'interior' && Number(pin.iz) === 98) {
          pin.iz = 97;
        }
      }
    }
  }

  // 5. Violet Gym 2F Sky-Walk Arena (1111) + 1F Lift (1110) floor tabs
  const m1110 = mapsMeta['1110'] as GuideMapMeta | undefined;
  if (m1110 && !mapsMeta['1111']) {
    const floors = [
      { z: 1110, l: '1F Lift' },
      { z: 1111, l: '2F Sky-Walk' },
    ];
    mapsMeta['1111'] = {
      t: 'Violet Gym (Falkner)',
      s: '2F Sky-Walk Arena',
      w: 386,
      h: 515,
      e: -1,
      int: 1,
      pz: 1034,
      pt: 'Violet City',
      ba: 'boss-falkner',
      fl: floors,
      p: [
        _trainerPinFromRec(1084, 'T1', 35.75, 62.52, 'East', 'Bird Keeper Abe', trainers),
        _trainerPinFromRec(1085, 'T2', 64.35, 48.23, 'West', 'Bird Keeper Rod', trainers),
        _trainerPinFromRec(1086, 'T3', 50.05, 23.22, 'South', 'Falkner', trainers),
        { k: 'interior', c: 'B1', x: 50.05, y: 80.39, l: '1F Lift', iz: 1110 },
      ],
    };
    m1110.t = 'Violet Gym (1F Lift)';
    m1110.fl = floors;
    delete m1110.ba;
    if (!m1110.p.some((p) => p.k === 'interior' && Number(p.iz) === 1111)) {
      m1110.p.push({ k: 'interior', c: 'B1', x: 50.0, y: 34.0, l: '2F Sky-Walk (Lift)', iz: 1111 });
    }
    const m1034 = mapsMeta['1034'] as GuideMapMeta | undefined;
    if (m1034?.p) {
      for (const pin of m1034.p) {
        if (pin.k === 'interior' && Number(pin.iz) === 1110) {
          pin.iz = 1111;
        }
      }
    }
  }

  // 6. Floccesy Ranch (445): seamless south bridge exit back to Route 20 (West, 446)
  const m445 = mapsMeta['445'] as GuideMapMeta | undefined;
  if (m445 && Array.isArray(m445.p) && !m445.p.some((p) => p.k === 'warp' && Number(p.tz) === 446)) {
    m445.p.push({
      k: 'warp',
      c: '',
      x: 71.3,
      y: 95.5,
      l: 'Route 20 (West)',
      tz: 446,
      ax: 71.3,
      ay: 95.5,
      w: 10.5,
      h: 3.0,
      ld: false,
      th: 'zone-446',
      tl: 'Route 20 (West, Floccesy Town to Floccesy Ranch)',
    });
  }
}

function _buildPathD(edge: GymOverlayEdge, w: number, h: number): string {
  const pts = edge.points;
  if (pts.length < 2) {
    return '';
  }
  const toPx = (pt: readonly [number, number]): readonly [number, number] => [
    +((pt[0] / 100) * w).toFixed(1),
    +((pt[1] / 100) * h).toFixed(1),
  ];
  if (pts.length === 2 && edge.curved) {
    const p0 = pts[0];
    const p1 = pts[1];
    if (!p0 || !p1) {
      return '';
    }
    const [x1, y1] = toPx(p0);
    const [x2, y2] = toPx(p1);
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len;
    const ny = dx / len;
    const bend = (edge.curved / 100) * Math.min(w, h) * 0.45;
    const cx = +(mx + nx * bend).toFixed(1);
    const cy = +(my + ny * bend).toFixed(1);
    return `M${x1} ${y1} Q${cx} ${cy} ${x2} ${y2}`;
  }
  const segs: string[] = [];
  for (let i = 0; i < pts.length; i++) {
    const pt = pts[i];
    if (!pt) {
      continue;
    }
    const [px, py] = toPx(pt);
    segs.push(`${i === 0 ? 'M' : 'L'}${px} ${py}`);
  }
  return segs.join(' ');
}

function _buildMidChevron(edge: GymOverlayEdge, w: number, h: number): string {
  const pts = edge.points;
  if (pts.length < 2) {
    return '';
  }
  const toPx = (pt: readonly [number, number]): readonly [number, number] => [(pt[0] / 100) * w, (pt[1] / 100) * h];
  let cx: number;
  let cy: number;
  let ux: number;
  let uy: number;
  if (pts.length === 2 && edge.curved) {
    const p0 = pts[0];
    const p1 = pts[1];
    if (!p0 || !p1) {
      return '';
    }
    const [x1, y1] = toPx(p0);
    const [x2, y2] = toPx(p1);
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len = Math.hypot(dx, dy) || 1;
    const bend = (edge.curved / 100) * Math.min(w, h) * 0.45;
    const qx = mx + (-dy / len) * bend;
    const qy = my + (dx / len) * bend;
    // Midpoint at t=0.5 on quadratic Bezier: 0.25*P0 + 0.5*Q + 0.25*P1; tangent = P1 - P0
    cx = 0.25 * x1 + 0.5 * qx + 0.25 * x2;
    cy = 0.25 * y1 + 0.5 * qy + 0.25 * y2;
    ux = dx / len;
    uy = dy / len;
  } else {
    // Longest segment midpoint
    let bestLen = 0;
    let bx1 = 0;
    let by1 = 0;
    let bx2 = 1;
    let by2 = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      if (!a || !b) {
        continue;
      }
      const [x1, y1] = toPx(a);
      const [x2, y2] = toPx(b);
      const segLen = Math.hypot(x2 - x1, y2 - y1);
      if (segLen > bestLen) {
        bestLen = segLen;
        bx1 = x1;
        by1 = y1;
        bx2 = x2;
        by2 = y2;
      }
    }
    if (bestLen < 26) {
      return '';
    }
    cx = (bx1 + bx2) / 2;
    cy = (by1 + by2) / 2;
    ux = (bx2 - bx1) / bestLen;
    uy = (by2 - by1) / bestLen;
  }
  const sz = Math.max(4.5, Math.min(7, Math.min(w, h) * 0.014));
  const px = -uy;
  const py = ux;
  const tipX = +(cx + ux * sz).toFixed(1);
  const tipY = +(cy + uy * sz).toFixed(1);
  const wing1X = +(cx - ux * sz * 0.7 + px * sz * 0.85).toFixed(1);
  const wing1Y = +(cy - uy * sz * 0.7 + py * sz * 0.85).toFixed(1);
  const wing2X = +(cx - ux * sz * 0.7 - px * sz * 0.85).toFixed(1);
  const wing2Y = +(cy - uy * sz * 0.7 - py * sz * 0.85).toFixed(1);
  return `M${wing1X} ${wing1Y} L${tipX} ${tipY} L${wing2X} ${wing2Y}`;
}

/**
 * Render an exact-aspect-ratio SVG connection layer placed inside `.atlas-viewport`
 * between `img.atlas-img` and `.atlas-pin` markers.
 */
export function buildGymOverlaySvgHtml(zid: number | string, width: number, height: number, instance = ''): string {
  const spec = hasGymOverlay(zid) ? GYM_OVERLAYS[zid] : undefined;
  if (!spec || width <= 0 || height <= 0) {
    return '';
  }
  const uid = `go-${spec.zid}${esc(instance)}`;
  const minDim = Math.min(width, height);
  const strokeFg = +Math.max(2.3, Math.min(3.6, minDim * 0.0085)).toFixed(2);
  const strokeBg = +(strokeFg + 2.4).toFixed(2);
  const nodeR = +Math.max(7.5, Math.min(11.5, minDim * 0.025)).toFixed(1);
  const fontSize = +Math.max(6.8, Math.min(9.5, nodeR * 0.82)).toFixed(1);

  const defsParts: string[] = [];
  for (const tone of _TONE_LIST) {
    const hex = TONE_HEX[tone];
    defsParts.push(
      `<marker id="${uid}-arr-${tone}" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="4.6" markerHeight="4.6" orient="auto-start-reverse">` +
        `<path d="M1 1.5 L8.5 5 L1 8.5 Z" fill="${hex}" stroke="#09090b" stroke-width="1.2" stroke-linejoin="round"/>` +
        `</marker>`,
    );
  }

  const edgeParts: string[] = [];
  for (const edge of spec.edges) {
    const d = _buildPathD(edge, width, height);
    if (!d) {
      continue;
    }
    const hex = TONE_HEX[edge.tone];
    const dashAttr = edge.dashed ? ' stroke-dasharray="7 5"' : '';
    const startAttr = edge.bidirectional ? ` marker-start="url(#${uid}-arr-${edge.tone})"` : '';
    const endAttr = ` marker-end="url(#${uid}-arr-${edge.tone})"`;
    const chev = _buildMidChevron(edge, width, height);
    const optCls = edge.optional ? ' is-optional' : '';
    edgeParts.push(
      `<g class="gym-path${optCls}" data-gid="${esc(edge.group)}" data-edge-id="${esc(edge.id)}">` +
        `<path class="gp-bg" d="${d}" fill="none" stroke="#09090b" stroke-opacity="0.88" stroke-width="${strokeBg}" stroke-linecap="round" stroke-linejoin="round"${dashAttr}/>` +
        `<path class="gp-fg" d="${d}" fill="none" stroke="${hex}" stroke-width="${strokeFg}" stroke-linecap="round" stroke-linejoin="round"${dashAttr}${startAttr}${endAttr}/>` +
        (chev
          ? `<path class="gp-chev-bg" d="${chev}" fill="none" stroke="#09090b" stroke-width="${strokeBg}" stroke-linecap="round" stroke-linejoin="round"/>` +
            `<path class="gp-chev-fg" d="${chev}" fill="none" stroke="${hex}" stroke-width="${strokeFg}" stroke-linecap="round" stroke-linejoin="round"/>`
          : '') +
        `</g>`,
    );
  }

  const nodeParts: string[] = [];
  for (const node of spec.nodes) {
    const nx = +((node.x / 100) * width).toFixed(1);
    const ny = +((node.y / 100) * height).toFixed(1);
    const hex = TONE_HEX[node.tone];
    const fg = TONE_TEXT[node.tone];
    const wide = node.label.length >= 3;
    const single = node.label.length === 1;
    const monoFont = "var(--font-mono),'JetBrains Mono',ui-monospace,monospace";
    let bodySvg: string;
    if (node.kind === 'switch') {
      const sq = +(nodeR * 1.56).toFixed(1);
      bodySvg =
        `<rect x="${+(nx - sq / 2).toFixed(1)}" y="${+(ny - sq / 2).toFixed(1)}" width="${sq}" height="${sq}" rx="2.5" transform="rotate(45 ${nx} ${ny})" fill="#09090b" stroke="${hex}" stroke-width="1.5"/>` +
        `<text x="${nx}" y="${+(ny + fontSize * 0.34).toFixed(1)}" text-anchor="middle" fill="${fg}" font-size="${+(fontSize * 0.9).toFixed(1)}" font-weight="800" font-family="${monoFont}">${esc(node.label)}</text>`;
    } else if (wide) {
      const bw = +(nodeR * 2.55).toFixed(1);
      const bh = +(nodeR * 1.75).toFixed(1);
      bodySvg =
        `<rect x="${+(nx - bw / 2).toFixed(1)}" y="${+(ny - bh / 2).toFixed(1)}" width="${bw}" height="${bh}" rx="3" fill="#09090b" stroke="${hex}" stroke-width="1.5"/>` +
        `<text x="${nx}" y="${+(ny + fontSize * 0.34).toFixed(1)}" text-anchor="middle" fill="${fg}" font-size="${+(fontSize * 0.88).toFixed(1)}" font-weight="800" font-family="${monoFont}">${esc(node.label)}</text>`;
    } else {
      const s = +(nodeR * (single ? 2.3 : 1.85)).toFixed(1);
      bodySvg =
        `<rect x="${+(nx - s / 2).toFixed(1)}" y="${+(ny - s / 2).toFixed(1)}" width="${s}" height="${s}" rx="3" fill="#09090b" stroke="${hex}" stroke-width="1.5"/>` +
        `<text x="${nx}" y="${+(ny + fontSize * (single ? 0.56 : 0.35)).toFixed(1)}" text-anchor="middle" fill="${fg}" font-size="${single ? fontSize * 1.6 : fontSize}" font-weight="800" font-family="${monoFont}">${esc(node.label)}</text>`;
    }
    nodeParts.push(
      `<g class="gym-node gym-node-${node.kind}" data-gid="${esc(node.group)}" tabindex="0" role="img" aria-label="${esc(node.title)}">` +
        `<title>${esc(node.title)}</title>${bodySvg}</g>`,
    );
  }

  return (
    `<svg class="gym-conn-svg" data-gym-svg="${spec.zid}" viewBox="0 0 ${width} ${height}" aria-label="${esc(spec.badge)}">` +
    `<defs>${defsParts.join('')}</defs>` +
    `<g class="gym-paths">${edgeParts.join('')}</g>` +
    `<g class="gym-nodes">${nodeParts.join('')}</g>` +
    `</svg>`
  );
}

/**
 * Compact inline Track / Connection Legend strip rendered directly below the Gym map.
 */
export function buildGymLegendHtml(zid: number | string): string {
  const spec = hasGymOverlay(zid) ? GYM_OVERLAYS[zid] : undefined;
  if (!spec) {
    return '';
  }
  const rows: string[] = [];
  for (const edge of spec.edges) {
    const hex = TONE_HEX[edge.tone];
    const lineCls = edge.dashed ? 'gym-leg-swatch is-dashed' : 'gym-leg-swatch';
    rows.push(
      `<button type="button" class="gym-leg-row" data-gid="${esc(edge.group)}" title="${esc(edge.detail)}">` +
        `<span class="${lineCls}" style="--gl-col:${hex}" aria-hidden="true"></span>` +
        `<span class="gym-leg-lbl">${esc(edge.label)}</span>` +
        `<span class="gym-leg-det">${esc(edge.detail)}</span>` +
        `</button>`,
    );
  }
  const hasWarpNodes = spec.nodes.some((n) => n.kind === 'warp');
  if (hasWarpNodes) {
    rows.push(
      `<button type="button" class="gym-leg-row" data-gid="warp" title="Green return warp pads send you back to the gym entrance">` +
        `<span class="gym-leg-swatch is-dot" style="--gl-col:${TONE_HEX.emerald}" aria-hidden="true"></span>` +
        `<span class="gym-leg-lbl">W1–W3 to W0</span>` +
        `<span class="gym-leg-det">Green warp pads return to Entrance</span>` +
        `</button>`,
    );
  }
  return (
    `<div class="gym-legend" data-gym-legend="${spec.zid}">` +
    `<div class="gym-leg-hdr">` +
    `<span class="gym-leg-badge">${esc(spec.badge)}</span>` +
    `<button type="button" class="gym-leg-toggle" data-gym-toggle="${spec.zid}" aria-pressed="true">Routes On</button>` +
    `</div>` +
    `<p class="gym-leg-sum">${esc(spec.summary)}</p>` +
    `<div class="gym-leg-grid">${rows.join('')}</div>` +
    `</div>`
  );
}

function _setHighlight(scope: HTMLElement | null, gid: string | null): void {
  if (!scope) {
    return;
  }
  const svgs = scope.querySelectorAll<SVGSVGElement>('.gym-conn-svg');
  const rows = scope.querySelectorAll<HTMLElement>('.gym-leg-row[data-gid]');
  gid ??= scope.querySelector<HTMLElement>('.gym-leg-row.is-pinned')?.dataset['gid'] ?? null;
  const active = Boolean(gid);
  for (const svg of svgs) {
    svg.classList.toggle('has-hi', active);
    svg.querySelectorAll<SVGElement>('[data-gid]').forEach((el) => {
      el.classList.toggle('is-hi', active && el.dataset['gid'] === gid);
    });
  }
  for (const row of rows) {
    row.classList.toggle('is-hi', active && row.dataset['gid'] === gid);
  }
}

/**
 * Attach interactive hover & toggle listeners to Gym overlay SVGs and legend strips.
 */
export function bindGymOverlayInteractions(root: ParentNode | null | undefined): void {
  if (!root || !('querySelectorAll' in root)) {
    return;
  }
  const containers = new Set<HTMLElement>();
  root.querySelectorAll<HTMLElement>('.gym-legend[data-gym-legend], .gym-conn-svg[data-gym-svg]').forEach((el) => {
    const scope =
      el.closest<HTMLElement>('.atlas-stage-col') ||
      el.closest<HTMLElement>('#atlas-modal-inner') ||
      el.closest<HTMLElement>('.route-spread');
    if (scope) {
      containers.add(scope);
    }
  });
  for (const scope of containers) {
    if (scope.dataset['gymBound'] === '1') {
      continue;
    }
    scope.dataset['gymBound'] = '1';
    scope.addEventListener('pointerover', (e) => {
      const target = e.target as Element | null;
      const hit = target?.closest<HTMLElement | SVGElement>('[data-gid]');
      if (hit && scope.contains(hit)) {
        _setHighlight(scope, hit.dataset['gid'] || null);
      }
    });
    scope.addEventListener('pointerout', (e) => {
      const target = e.target as Element | null;
      const related = e.relatedTarget as Element | null;
      if (target?.closest('[data-gid]') && !related?.closest('[data-gid]')) {
        _setHighlight(scope, null);
      }
    });
    scope.addEventListener('focusin', (e) => {
      const target = e.target as Element | null;
      const hit = target?.closest<HTMLElement | SVGElement>('[data-gid]');
      if (hit && scope.contains(hit)) {
        _setHighlight(scope, hit.dataset['gid'] || null);
      }
    });
    scope.addEventListener('focusout', (e) => {
      const related = e.relatedTarget as Element | null;
      if (!related?.closest('[data-gid]')) {
        _setHighlight(scope, null);
      }
    });
    scope.addEventListener('click', (e) => {
      const target = e.target as Element | null;
      const toggle = target?.closest<HTMLButtonElement>('.gym-leg-toggle');
      if (toggle && scope.contains(toggle)) {
        e.stopPropagation();
        const hidden = scope.classList.toggle('gym-routes-hidden');
        toggle.setAttribute('aria-pressed', String(!hidden));
        toggle.textContent = hidden ? 'Routes Off' : 'Routes On';
        return;
      }
      const row = target?.closest<HTMLElement>('.gym-leg-row[data-gid]');
      if (row && scope.contains(row)) {
        const cur = row.classList.contains('is-pinned');
        scope.querySelectorAll<HTMLElement>('.gym-leg-row.is-pinned').forEach((r) => r.classList.remove('is-pinned'));
        if (cur) {
          _setHighlight(scope, null);
        } else {
          row.classList.add('is-pinned');
          _setHighlight(scope, row.dataset['gid'] || null);
        }
      }
    });
  }
}
