export const FEATURES_BASE_NOTE = {
  kicker: 'Foundation · Boundless Black 2 v1.1.0',
  headline: 'Includes every Boundless Black 2 feature',
  headerLead: 'Vol. II includes every Boundless Black 2 feature and all of Vol. I.',
  summary:
    'Vol. I, Vol. II, and the New 3DS port all start from magickappy’s Boundless Black 2 v1.1.0. Every build keeps all 1,025 Gens 1–9 Pokémon, Mega Evolution, the Johto second region, Following Pokémon, DexNav, and Global EXP Share, then stacks clean modular layers on top.',
  href: 'https://magickappy.github.io/boundless-black-2/',
  linkLabel: 'Original Boundless Black 2 site',
  stackAria: 'How this project layers on Boundless Black 2',
  stack: [
    {
      id: 'base',
      name: 'Boundless Black 2',
      hint: 'Original v1.1.0 hack (magickappy)',
      anchor: 'features-base',
    },
    {
      id: 'vol1',
      name: 'Vol. I',
      hint: 'Engine, UI, QoL, OST & opt-in Nuzlocke',
      anchor: 'features-vol1',
    },
    {
      id: 'vol2',
      name: 'Vol. II',
      hint: '16 badges, three modes and a new reason to revisit Johto',
      anchor: 'features-vol2',
    },
    {
      id: 'vol3',
      name: 'Vol. III',
      hint: '24 Badges · New 3DS Exclusive',
      anchor: 'features-vol3',
    },
    {
      id: '3ds',
      name: 'New 3DS',
      hint: 'Widescreen, 60 FPS, stereo 3D, Multiplayer & LiveSync',
      anchor: 'features-3ds',
    },
  ],
} as const;
