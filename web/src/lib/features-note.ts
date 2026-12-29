export const FEATURES_BASE_NOTE = {
  kicker: 'Foundation · Boundless Black 2 v1.1.0',
  headline: 'Includes every Boundless Black 2 feature',
  headerLead: 'Pokémon Unwritten includes every Boundless Black 2 feature and everything from Vol. I.',
  summary:
    'Vol. I, Pokémon Unwritten, and the New 3DS port all build on magickappy’s Boundless Black 2 v1.1.0. Every build keeps all 1,025 Pokémon, Mega Evolution, the Johto region, Following Pokémon, DexNav, and Global EXP Share.',
  href: 'https://magickappy.github.io/boundless-black-2/',
  linkLabel: 'Original Boundless Black 2 site',
  stackAria: 'How the project layers on Boundless Black 2',
  stack: [
    {
      id: 'base',
      name: 'Boundless Black 2',
      hint: 'Original v1.1.0 ROM hack by magickappy',
      anchor: 'features-base',
    },
    {
      id: 'vol1',
      name: 'Vol. I',
      hint: 'Engine, UI, QoL, audio, and opt-in Nuzlocke',
      anchor: 'features-vol1',
    },
    {
      id: 'unwritten',
      name: 'Unwritten',
      hint: '32 badges across 5 regions, full rebalance, New 3DS exclusive',
      anchor: 'features-unwritten',
    },
    {
      id: '3ds',
      name: 'New 3DS',
      hint: 'Widescreen, 60 FPS, stereo 3D, multiplayer, and LiveSync',
      anchor: 'features-3ds',
    },
  ],
} as const;
