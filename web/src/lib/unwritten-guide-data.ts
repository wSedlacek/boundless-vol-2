import source from './unwritten-data.json';

// The export uses original area and trainer names as keys. Keep those stable for links and saves.
const introductions: Record<string, [string, string]> = {
  act1: [
    'Act 1 · Unova',
    'A gift from Professor Juniper sends you, Bianca and Cheren out of Nuvema Town. N has a question for you. What do your Pokémon want?',
  ],
  act2: [
    'Act 2 · Unova, Two Years Later',
    'Bianca arrives in Aspertia City with a starter for Rosa. Cheren has a new job, and he’s ready to give you your first Gym battle.',
  ],
  act3: [
    'Act 3 · Johto & Mt. Silver',
    'Rosa starts over in Johto and goes looking for Hilbert. Team Rocket gets to him first, and the search for him runs all the way to Kanto. Red waits on Mt. Silver afterward.',
  ],
};
const milestones: Record<string, string> = {
  ancient_key_stone:
    'Meet Lenora and Professor Juniper at the Desert Resort with three badges to unlock Mega Evolution.',
  liberty_pass:
    'After beating Burgh, collect the Liberty Pass at Liberty Pier and sail to Liberty Garden to find Victini.',
  bw1_e4_climax: 'Defeat the Elite Four to raise your level cap to 58 before facing N and Ghetsis.',
  act2_timeskip:
    'Rosa starts in Aspertia City. If Hilbert went first, his Pokémon and Mega Stones stay in storage until he joins her at Kanto’s Power Plant.',
  act3_reunion:
    'Hilbert joins Rosa for good at Kanto’s Power Plant. From then on, press SELECT to switch between Rosa and Hilbert. After the true ending, choose Continue to receive Celebi in Nuvema Town. Choose Time Travel from Celebi’s party menu anywhere you can Fly. It opens the other era’s map. Press R to switch eras, then pick a visited destination. Your party, boxes and Bag travel with you. Time Travel uses no move slot and never saves automatically. You can box Celebi, but you cannot release it. If you box it in the past, use R on the Town Map to return.',
};
const heroes: Record<string, string> = { act1: 'Hilbert', act2: 'Rosa', act3: 'Rosa & Hilbert' };
const timing: Record<string, string> = { act2_timeskip: 'Two years later', act3_reunion: 'After beating Clair' };
export const guideData = {
  ...source,
  acts: source.acts.map((act) => ({
    ...act,
    protagonist: heroes[act.id] ?? act.protagonist,
    levelRange: act.id === 'act1' ? 'Lv 5–58' : act.levelRange,
    caps: act.id === 'act1' ? act.caps.filter((cap) => cap <= 58) : act.caps,
    title: introductions[act.id]?.[0] ?? act.title,
    highlight: introductions[act.id]?.[1] ?? act.highlight,
  })),
  milestones: source.milestones
    .filter((ms) => ms.id !== 'bw1_postgame')
    .map((ms) => ({
      ...ms,
      act: ms.act.replace(/I+$/, (n) => String(n.length)),
      when: timing[ms.id] ?? ms.when,
      title: ms.title,
      detail: milestones[ms.id] ?? ms.detail,
    })),
  megaOrigin: {
    ...source.megaOrigin,
    location: 'Desert Resort · Relic Castle after beating Burgh',
  },
  statics: {
    ...source.statics,
    linked: source.statics.linked.map((st) => ({
      ...st,
      location: st.location.replaceAll(/ \(BW1 Exclusive\)| - BW1 Exclusive/g, ''),
    })),
  },
  bosses: source.bosses.map((b) => ({
    ...b,
    bw2Contrast: b.bw2Contrast.replace('2 years later in BW2,', 'Two years later,'),
  })),
  extraBosses: source.extraBosses.map((b) => ({
    ...b,
    note: b.note.replace('BW1 ', ''),
  })),
  successionRoutes: source.successionRoutes.map((r) => ({
    ...r,
    note: r.note.replace(' from BW1', '').replaceAll(/BW1(?:'s)? /g, ''),
  })),
};
