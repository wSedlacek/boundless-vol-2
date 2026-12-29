import { getArtWrapPolygon } from './editorial-art-contours';

export type EditorialArtSlug =
  | 'kyurem-black'
  | 'kyurem-white'
  | 'kyurem'
  | 'reshiram'
  | 'zekrom'
  | 'snivy'
  | 'tepig'
  | 'oshawott'
  | 'servine'
  | 'pignite'
  | 'dewott'
  | 'serperior'
  | 'emboar'
  | 'samurott'
  | 'lucario'
  | 'zoroark'
  | 'volcarona'
  | 'haxorus'
  | 'hydreigon'
  | 'excadrill'
  | 'genesect'
  | 'victini'
  | 'keldeo'
  | 'meloetta'
  | 'stoutland'
  | 'scolipede'
  | 'leavanny'
  | 'zebstrika'
  | 'swanna'
  | 'jellicent'
  | 'cobalion'
  | 'terrakion'
  | 'virizion'
  | 'lugia'
  | 'ho-oh'
  | 'suicune'
  | 'mewtwo'
  | 'rayquaza'
  | 'pikachu'
  | 'tyranitar'
  | 'dragonite'
  | 'ampharos'
  | 'scizor'
  | 'gengar'
  | 'kingdra'
  | 'articuno'
  | 'zapdos'
  | 'moltres'
  | 'articuno-galar'
  | 'zapdos-galar'
  | 'moltres-galar'
  | 'mew'
  | 'raikou'
  | 'entei'
  | 'celebi'
  | 'regirock'
  | 'regice'
  | 'registeel'
  | 'latias'
  | 'latios'
  | 'kyogre'
  | 'groudon'
  | 'jirachi'
  | 'deoxys'
  | 'uxie'
  | 'mesprit'
  | 'azelf'
  | 'dialga'
  | 'palkia'
  | 'heatran'
  | 'regigigas'
  | 'giratina'
  | 'giratina-origin'
  | 'cresselia'
  | 'phione'
  | 'manaphy'
  | 'darkrai'
  | 'shaymin'
  | 'arceus'
  | 'tornadus'
  | 'thundurus'
  | 'landorus'
  | 'floette-eternal'
  | 'xerneas'
  | 'yveltal'
  | 'zygarde'
  | 'diancie'
  | 'hoopa'
  | 'volcanion'
  | 'type-null'
  | 'silvally'
  | 'tapu-koko'
  | 'tapu-lele'
  | 'tapu-bulu'
  | 'tapu-fini'
  | 'cosmog'
  | 'cosmoem'
  | 'solgaleo'
  | 'lunala'
  | 'nihilego'
  | 'buzzwole'
  | 'pheromosa'
  | 'xurkitree'
  | 'celesteela'
  | 'kartana'
  | 'guzzlord'
  | 'necrozma'
  | 'magearna'
  | 'marshadow'
  | 'poipole'
  | 'naganadel'
  | 'stakataka'
  | 'blacephalon'
  | 'zeraora'
  | 'meltan'
  | 'melmetal'
  | 'zacian'
  | 'zamazenta'
  | 'eternatus'
  | 'kubfu'
  | 'urshifu'
  | 'zarude'
  | 'regieleki'
  | 'regidrago'
  | 'glastrier'
  | 'spectrier'
  | 'calyrex'
  | 'enamorus'
  | 'wo-chien'
  | 'chien-pao'
  | 'ting-lu'
  | 'chi-yu'
  | 'koraidon'
  | 'miraidon'
  | 'walking-wake'
  | 'iron-leaves'
  | 'okidogi'
  | 'munkidori'
  | 'fezandipiti'
  | 'ogerpon'
  | 'gouging-fire'
  | 'raging-bolt'
  | 'iron-boulder'
  | 'iron-crown'
  | 'terapagos'
  | 'pecharunt'
  | 'bulbasaur'
  | 'venusaur'
  | 'charmander'
  | 'charizard'
  | 'squirtle'
  | 'blastoise'
  | 'chikorita'
  | 'bayleef'
  | 'meganium'
  | 'cyndaquil'
  | 'typhlosion'
  | 'totodile'
  | 'feraligatr'
  | 'treecko'
  | 'sceptile'
  | 'torchic'
  | 'combusken'
  | 'blaziken'
  | 'mudkip'
  | 'swampert'
  | 'turtwig'
  | 'torterra'
  | 'chimchar'
  | 'infernape'
  | 'piplup'
  | 'empoleon'
  | 'chespin'
  | 'chesnaught'
  | 'fennekin'
  | 'delphox'
  | 'froakie'
  | 'frogadier'
  | 'greninja'
  | 'rowlet'
  | 'decidueye'
  | 'litten'
  | 'incineroar'
  | 'popplio'
  | 'primarina'
  | 'grookey'
  | 'rillaboom'
  | 'scorbunny'
  | 'cinderace'
  | 'sobble'
  | 'inteleon'
  | 'sprigatito'
  | 'meowscarada'
  | 'fuecoco'
  | 'skeledirge'
  | 'quaxly'
  | 'quaquaval'
  | 'pidgeot'
  | 'magikarp'
  | 'gyarados'
  | 'lapras'
  | 'eevee'
  | 'snorlax'
  | 'dratini'
  | 'quilava'
  | 'mareep'
  | 'sudowoodo'
  | 'wooper'
  | 'steelix'
  | 'heracross'
  | 'slugma'
  | 'houndoom'
  | 'tyrogue'
  | 'miltank'
  | 'taillow'
  | 'gardevoir'
  | 'salamence'
  | 'metagross'
  | 'pachirisu'
  | 'happiny'
  | 'spiritomb'
  | 'gible'
  | 'garchomp'
  | 'riolu'
  | 'magnezone'
  | 'togekiss'
  | 'mamoswine'
  | 'rotom'
  | 'musharna'
  | 'krookodile'
  | 'crustle'
  | 'zorua'
  | 'cinccino'
  | 'reuniclus'
  | 'deerling'
  | 'klinklang'
  | 'eelektross'
  | 'chandelure'
  | 'mienshao'
  | 'bisharp'
  | 'braviary'
  | 'mandibuzz'
  | 'larvesta'
  | 'aegislash'
  | 'mimikyu'
  | 'runerigus'
  | 'dragapult'
  | 'tinkaton'
  | 'annihilape'
  | 'kingambit'
  | 'baxcalibur'
  | 'starmie'
  | 'alakazam'
  | 'arcanine'
  | 'cranidos'
  | 'roserade'
  | 'mawile'
  | 'glalie'
  | 'raichu'
  | 'weavile';

export interface EditorialArtEntry {
  readonly slug: EditorialArtSlug;
  readonly nationalDex: number;
  readonly name: string;
  readonly alt: string;
  readonly accentHue: number;
  readonly url: string;
}

function getAssetBaseUrl(): string {
  const rawBase = import.meta.env.BASE_URL || '/';
  return rawBase.endsWith('/') ? rawBase : `${rawBase}/`;
}

export function getEditorialArtUrl(slug: string): string {
  return `${getAssetBaseUrl()}art/${slug}.webp`;
}

export function getEditorialArtWrapPolygon(slug: string, side: 'left' | 'right' = 'left'): string | null {
  return getArtWrapPolygon(`/art/${slug}.webp`, side);
}

export function getTrainerArtWrapPolygon(slug: string, side: 'left' | 'right' = 'left'): string | null {
  return getArtWrapPolygon(`/art/trainers/${slug}.webp`, side);
}

const BOSS_GYM_ACCENTS: Readonly<Record<string, string>> = {
  cheren: 'normal',
  roxie: 'poison',
  burgh: 'bug',
  elesa: 'electric',
  clay: 'ground',
  skyla: 'flying',
  drayden: 'dragon',
  marlon: 'water',
  shauntal: 'ghost',
  grimsley: 'dark',
  caitlin: 'psychic',
  marshal: 'fighting',
  iris: 'champion',
  ghetsis: 'dark',
  colress: 'steel',
  brycen: 'ice',
  lenora: 'normal',
  chili: 'fire',
  cilan: 'grass',
  cress: 'water',
  falkner: 'flying',
  bugsy: 'bug',
  whitney: 'normal',
  morty: 'ghost',
  chuck: 'fighting',
  jasmine: 'steel',
  pryce: 'ice',
  clair: 'dragon',
  will: 'psychic',
  koga: 'poison',
  bruno: 'fighting',
  karen: 'dark',
  lance: 'dragon',
  red: 'champion',
  brock: 'rock',
  misty: 'water',
  'lt-surge': 'electric',
  erika: 'grass',
  sabrina: 'psychic',
  blaine: 'fire',
  janine: 'poison',
  giovanni: 'ground',
  wattson: 'electric',
  steven: 'steel',
  wallace: 'water',
  'crasher-wake': 'water',
  cyrus: 'dark',
  roark: 'rock',
  gardenia: 'grass',
  fantina: 'ghost',
  maylene: 'fighting',
  byron: 'steel',
  candice: 'ice',
  volkner: 'electric',
  aaron: 'bug',
  bertha: 'ground',
  flint: 'fire',
  lucian: 'psychic',
  cynthia: 'champion',
  mars: 'dark',
  jupiter: 'dark',
  saturn: 'dark',
  blue: 'champion',
  valerie: 'fairy',
  clemont: 'electric',
  korrina: 'fighting',
  diantha: 'champion',
  lysandre: 'fire',
  guzma: 'bug',
  plumeria: 'poison',
  lusamine: 'psychic',
  nessa: 'water',
  leon: 'champion',
  iono: 'electric',
};

export function resolveBossGymAccent(bossSlugOrName: string): string | null {
  const raw = bossSlugOrName
    .trim()
    .toLowerCase()
    .replace(/^#?boss[-_:]/, '');
  if (raw && Object.hasOwn(BOSS_GYM_ACCENTS, raw)) {
    return BOSS_GYM_ACCENTS[raw] ?? null;
  }
  const slug = resolveTrainerArtSlug(bossSlugOrName);
  return slug && Object.hasOwn(BOSS_GYM_ACCENTS, slug) ? (BOSS_GYM_ACCENTS[slug] ?? null) : null;
}

interface StarterMatchupPreview {
  readonly playerSlug: EditorialArtSlug;
  readonly playerName: string;
  readonly rivalSlug: EditorialArtSlug;
  readonly rivalName: string;
}

export const RIVAL_STARTER_MATCHUPS: Readonly<Record<'snivy' | 'tepig' | 'oshawott', StarterMatchupPreview>> = {
  snivy: {
    playerSlug: 'snivy',
    playerName: 'Snivy',
    rivalSlug: 'tepig',
    rivalName: 'Tepig',
  },
  tepig: {
    playerSlug: 'tepig',
    playerName: 'Tepig',
    rivalSlug: 'oshawott',
    rivalName: 'Oshawott',
  },
  oshawott: {
    playerSlug: 'oshawott',
    playerName: 'Oshawott',
    rivalSlug: 'snivy',
    rivalName: 'Snivy',
  },
};

function entry(
  slug: EditorialArtSlug,
  nationalDex: number,
  name: string,
  alt: string,
  accentHue: number,
): EditorialArtEntry {
  return {
    slug,
    nationalDex,
    name,
    alt,
    accentHue,
    url: getEditorialArtUrl(slug),
  };
}

export const EDITORIAL_ART_CATALOG: Readonly<Record<EditorialArtSlug, EditorialArtEntry>> = {
  'kyurem-black': entry('kyurem-black', 10_022, 'Black Kyurem', 'Official artwork of Black Kyurem', 214),
  'kyurem-white': entry('kyurem-white', 10_023, 'White Kyurem', 'Official artwork of White Kyurem', 24),
  kyurem: entry('kyurem', 646, 'Kyurem', 'Official artwork of Kyurem', 202),
  reshiram: entry('reshiram', 643, 'Reshiram', 'Official artwork of Reshiram', 28),
  zekrom: entry('zekrom', 644, 'Zekrom', 'Official artwork of Zekrom', 222),
  snivy: entry('snivy', 495, 'Snivy', 'Official artwork of Snivy', 142),
  tepig: entry('tepig', 498, 'Tepig', 'Official artwork of Tepig', 20),
  oshawott: entry('oshawott', 501, 'Oshawott', 'Official artwork of Oshawott', 200),
  servine: entry('servine', 496, 'Servine', 'Official artwork of Servine', 142),
  pignite: entry('pignite', 499, 'Pignite', 'Official artwork of Pignite', 18),
  dewott: entry('dewott', 502, 'Dewott', 'Official artwork of Dewott', 204),
  serperior: entry('serperior', 497, 'Serperior', 'Official artwork of Serperior', 144),
  emboar: entry('emboar', 500, 'Emboar', 'Official artwork of Emboar', 16),
  samurott: entry('samurott', 503, 'Samurott', 'Official artwork of Samurott', 208),
  lucario: entry('lucario', 448, 'Lucario', 'Official artwork of Lucario', 216),
  zoroark: entry('zoroark', 571, 'Zoroark', 'Official artwork of Zoroark', 348),
  volcarona: entry('volcarona', 637, 'Volcarona', 'Official artwork of Volcarona', 26),
  haxorus: entry('haxorus', 612, 'Haxorus', 'Official artwork of Haxorus', 86),
  hydreigon: entry('hydreigon', 635, 'Hydreigon', 'Official artwork of Hydreigon', 266),
  excadrill: entry('excadrill', 530, 'Excadrill', 'Official artwork of Excadrill', 12),
  genesect: entry('genesect', 649, 'Genesect', 'Official artwork of Genesect', 286),
  victini: entry('victini', 494, 'Victini', 'Official artwork of Victini', 32),
  keldeo: entry('keldeo', 647, 'Keldeo', 'Official artwork of Keldeo', 194),
  meloetta: entry('meloetta', 648, 'Meloetta', 'Official artwork of Meloetta', 162),
  stoutland: entry('stoutland', 508, 'Stoutland', 'Official artwork of Stoutland', 38),
  scolipede: entry('scolipede', 545, 'Scolipede', 'Official artwork of Scolipede', 322),
  leavanny: entry('leavanny', 542, 'Leavanny', 'Official artwork of Leavanny', 112),
  zebstrika: entry('zebstrika', 523, 'Zebstrika', 'Official artwork of Zebstrika', 48),
  swanna: entry('swanna', 581, 'Swanna', 'Official artwork of Swanna', 204),
  jellicent: entry('jellicent', 593, 'Jellicent', 'Official artwork of Jellicent', 196),
  cobalion: entry('cobalion', 638, 'Cobalion', 'Official artwork of Cobalion', 206),
  terrakion: entry('terrakion', 639, 'Terrakion', 'Official artwork of Terrakion', 34),
  virizion: entry('virizion', 640, 'Virizion', 'Official artwork of Virizion', 136),
  lugia: entry('lugia', 249, 'Lugia', 'Official artwork of Lugia', 214),
  'ho-oh': entry('ho-oh', 250, 'Ho-Oh', 'Official artwork of Ho-Oh', 30),
  suicune: entry('suicune', 245, 'Suicune', 'Official artwork of Suicune', 198),
  mewtwo: entry('mewtwo', 150, 'Mewtwo', 'Official artwork of Mewtwo', 278),
  rayquaza: entry('rayquaza', 384, 'Rayquaza', 'Official artwork of Rayquaza', 148),
  pikachu: entry('pikachu', 25, 'Pikachu', 'Official artwork of Pikachu', 46),
  tyranitar: entry('tyranitar', 248, 'Tyranitar', 'Official artwork of Tyranitar', 102),
  dragonite: entry('dragonite', 149, 'Dragonite', 'Official artwork of Dragonite', 34),
  ampharos: entry('ampharos', 181, 'Ampharos', 'Official artwork of Ampharos', 44),
  scizor: entry('scizor', 212, 'Scizor', 'Official artwork of Scizor', 356),
  gengar: entry('gengar', 94, 'Gengar', 'Official artwork of Gengar', 274),
  kingdra: entry('kingdra', 230, 'Kingdra', 'Official artwork of Kingdra', 206),
  articuno: entry('articuno', 144, 'Articuno', 'Official artwork of Articuno', 192),
  zapdos: entry('zapdos', 145, 'Zapdos', 'Official artwork of Zapdos', 48),
  moltres: entry('moltres', 146, 'Moltres', 'Official artwork of Moltres', 22),
  'articuno-galar': entry('articuno-galar', 10_169, 'Galarian Articuno', 'Official artwork of Galarian Articuno', 286),
  'zapdos-galar': entry('zapdos-galar', 10_170, 'Galarian Zapdos', 'Official artwork of Galarian Zapdos', 18),
  'moltres-galar': entry('moltres-galar', 10_171, 'Galarian Moltres', 'Official artwork of Galarian Moltres', 344),
  mew: entry('mew', 151, 'Mew', 'Official artwork of Mew', 326),
  raikou: entry('raikou', 243, 'Raikou', 'Official artwork of Raikou', 48),
  entei: entry('entei', 244, 'Entei', 'Official artwork of Entei', 22),
  celebi: entry('celebi', 251, 'Celebi', 'Official artwork of Celebi', 326),
  regirock: entry('regirock', 377, 'Regirock', 'Official artwork of Regirock', 40),
  regice: entry('regice', 378, 'Regice', 'Official artwork of Regice', 192),
  registeel: entry('registeel', 379, 'Registeel', 'Official artwork of Registeel', 212),
  latias: entry('latias', 380, 'Latias', 'Official artwork of Latias', 248),
  latios: entry('latios', 381, 'Latios', 'Official artwork of Latios', 248),
  kyogre: entry('kyogre', 382, 'Kyogre', 'Official artwork of Kyogre', 206),
  groudon: entry('groudon', 383, 'Groudon', 'Official artwork of Groudon', 32),
  jirachi: entry('jirachi', 385, 'Jirachi', 'Official artwork of Jirachi', 212),
  deoxys: entry('deoxys', 386, 'Deoxys', 'Official artwork of Deoxys', 326),
  uxie: entry('uxie', 480, 'Uxie', 'Official artwork of Uxie', 326),
  mesprit: entry('mesprit', 481, 'Mesprit', 'Official artwork of Mesprit', 326),
  azelf: entry('azelf', 482, 'Azelf', 'Official artwork of Azelf', 326),
  dialga: entry('dialga', 483, 'Dialga', 'Official artwork of Dialga', 212),
  palkia: entry('palkia', 484, 'Palkia', 'Official artwork of Palkia', 206),
  heatran: entry('heatran', 485, 'Heatran', 'Official artwork of Heatran', 22),
  regigigas: entry('regigigas', 486, 'Regigigas', 'Official artwork of Regigigas', 38),
  giratina: entry('giratina', 487, 'Giratina', 'Official artwork of Giratina', 270),
  'giratina-origin': entry('giratina-origin', 10_007, 'Origin Giratina', 'Official artwork of Origin Giratina', 272),
  cresselia: entry('cresselia', 488, 'Cresselia', 'Official artwork of Cresselia', 326),
  phione: entry('phione', 489, 'Phione', 'Official artwork of Phione', 206),
  manaphy: entry('manaphy', 490, 'Manaphy', 'Official artwork of Manaphy', 206),
  darkrai: entry('darkrai', 491, 'Darkrai', 'Official artwork of Darkrai', 262),
  shaymin: entry('shaymin', 492, 'Shaymin', 'Official artwork of Shaymin', 136),
  arceus: entry('arceus', 493, 'Arceus', 'Official artwork of Arceus', 38),
  tornadus: entry('tornadus', 641, 'Tornadus', 'Official artwork of Tornadus', 204),
  thundurus: entry('thundurus', 642, 'Thundurus', 'Official artwork of Thundurus', 48),
  landorus: entry('landorus', 645, 'Landorus', 'Official artwork of Landorus', 32),
  'floette-eternal': entry(
    'floette-eternal',
    10_061,
    'Eternal Flower Floette',
    'Official artwork of Eternal Flower Floette',
    340,
  ),
  xerneas: entry('xerneas', 716, 'Xerneas', 'Official artwork of Xerneas', 334),
  yveltal: entry('yveltal', 717, 'Yveltal', 'Official artwork of Yveltal', 262),
  zygarde: entry('zygarde', 718, 'Zygarde', 'Official artwork of Zygarde', 248),
  diancie: entry('diancie', 719, 'Diancie', 'Official artwork of Diancie', 40),
  hoopa: entry('hoopa', 720, 'Hoopa', 'Official artwork of Hoopa', 326),
  volcanion: entry('volcanion', 721, 'Volcanion', 'Official artwork of Volcanion', 22),
  'type-null': entry('type-null', 772, 'Type: Null', 'Official artwork of Type: Null', 218),
  silvally: entry('silvally', 773, 'Silvally', 'Official artwork of Silvally', 38),
  'tapu-koko': entry('tapu-koko', 785, 'Tapu Koko', 'Official artwork of Tapu Koko', 46),
  'tapu-lele': entry('tapu-lele', 786, 'Tapu Lele', 'Official artwork of Tapu Lele', 332),
  'tapu-bulu': entry('tapu-bulu', 787, 'Tapu Bulu', 'Official artwork of Tapu Bulu', 132),
  'tapu-fini': entry('tapu-fini', 788, 'Tapu Fini', 'Official artwork of Tapu Fini', 204),
  cosmog: entry('cosmog', 789, 'Cosmog', 'Official artwork of Cosmog', 326),
  cosmoem: entry('cosmoem', 790, 'Cosmoem', 'Official artwork of Cosmoem', 326),
  solgaleo: entry('solgaleo', 791, 'Solgaleo', 'Official artwork of Solgaleo', 326),
  lunala: entry('lunala', 792, 'Lunala', 'Official artwork of Lunala', 326),
  nihilego: entry('nihilego', 793, 'Nihilego', 'Official artwork of Nihilego', 40),
  buzzwole: entry('buzzwole', 794, 'Buzzwole', 'Official artwork of Buzzwole', 96),
  pheromosa: entry('pheromosa', 795, 'Pheromosa', 'Official artwork of Pheromosa', 96),
  xurkitree: entry('xurkitree', 796, 'Xurkitree', 'Official artwork of Xurkitree', 48),
  celesteela: entry('celesteela', 797, 'Celesteela', 'Official artwork of Celesteela', 212),
  kartana: entry('kartana', 798, 'Kartana', 'Official artwork of Kartana', 136),
  guzzlord: entry('guzzlord', 799, 'Guzzlord', 'Official artwork of Guzzlord', 262),
  necrozma: entry('necrozma', 800, 'Necrozma', 'Official artwork of Necrozma', 326),
  magearna: entry('magearna', 801, 'Magearna', 'Official artwork of Magearna', 212),
  marshadow: entry('marshadow', 802, 'Marshadow', 'Official artwork of Marshadow', 14),
  poipole: entry('poipole', 803, 'Poipole', 'Official artwork of Poipole', 292),
  naganadel: entry('naganadel', 804, 'Naganadel', 'Official artwork of Naganadel', 292),
  stakataka: entry('stakataka', 805, 'Stakataka', 'Official artwork of Stakataka', 40),
  blacephalon: entry('blacephalon', 806, 'Blacephalon', 'Official artwork of Blacephalon', 22),
  zeraora: entry('zeraora', 807, 'Zeraora', 'Official artwork of Zeraora', 48),
  meltan: entry('meltan', 808, 'Meltan', 'Official artwork of Meltan', 212),
  melmetal: entry('melmetal', 809, 'Melmetal', 'Official artwork of Melmetal', 212),
  zacian: entry('zacian', 888, 'Zacian', 'Official artwork of Zacian', 334),
  zamazenta: entry('zamazenta', 889, 'Zamazenta', 'Official artwork of Zamazenta', 14),
  eternatus: entry('eternatus', 890, 'Eternatus', 'Official artwork of Eternatus', 292),
  kubfu: entry('kubfu', 891, 'Kubfu', 'Official artwork of Kubfu', 14),
  urshifu: entry('urshifu', 892, 'Urshifu', 'Official artwork of Urshifu', 14),
  zarude: entry('zarude', 893, 'Zarude', 'Official artwork of Zarude', 262),
  regieleki: entry('regieleki', 894, 'Regieleki', 'Official artwork of Regieleki', 48),
  regidrago: entry('regidrago', 895, 'Regidrago', 'Official artwork of Regidrago', 248),
  glastrier: entry('glastrier', 896, 'Glastrier', 'Official artwork of Glastrier', 192),
  spectrier: entry('spectrier', 897, 'Spectrier', 'Official artwork of Spectrier', 270),
  calyrex: entry('calyrex', 898, 'Calyrex', 'Official artwork of Calyrex', 326),
  enamorus: entry('enamorus', 905, 'Enamorus', 'Official artwork of Enamorus', 334),
  'wo-chien': entry('wo-chien', 1001, 'Wo-Chien', 'Official artwork of Wo-Chien', 132),
  'chien-pao': entry('chien-pao', 1002, 'Chien-Pao', 'Official artwork of Chien-Pao', 196),
  'ting-lu': entry('ting-lu', 1003, 'Ting-Lu', 'Official artwork of Ting-Lu', 28),
  'chi-yu': entry('chi-yu', 1004, 'Chi-Yu', 'Official artwork of Chi-Yu', 18),
  koraidon: entry('koraidon', 1007, 'Koraidon', 'Official artwork of Koraidon', 14),
  miraidon: entry('miraidon', 1008, 'Miraidon', 'Official artwork of Miraidon', 48),
  'walking-wake': entry('walking-wake', 1009, 'Walking Wake', 'Official artwork of Walking Wake', 206),
  'iron-leaves': entry('iron-leaves', 1010, 'Iron Leaves', 'Official artwork of Iron Leaves', 142),
  okidogi: entry('okidogi', 1014, 'Okidogi', 'Official artwork of Okidogi', 292),
  munkidori: entry('munkidori', 1015, 'Munkidori', 'Official artwork of Munkidori', 292),
  fezandipiti: entry('fezandipiti', 1016, 'Fezandipiti', 'Official artwork of Fezandipiti', 292),
  ogerpon: entry('ogerpon', 1017, 'Ogerpon', 'Official artwork of Ogerpon', 136),
  'gouging-fire': entry('gouging-fire', 1020, 'Gouging Fire', 'Official artwork of Gouging Fire', 18),
  'raging-bolt': entry('raging-bolt', 1021, 'Raging Bolt', 'Official artwork of Raging Bolt', 48),
  'iron-boulder': entry('iron-boulder', 1022, 'Iron Boulder', 'Official artwork of Iron Boulder', 36),
  'iron-crown': entry('iron-crown', 1023, 'Iron Crown', 'Official artwork of Iron Crown', 210),
  terapagos: entry('terapagos', 1024, 'Terapagos', 'Official artwork of Terapagos', 38),
  pecharunt: entry('pecharunt', 1025, 'Pecharunt', 'Official artwork of Pecharunt', 292),
  bulbasaur: entry('bulbasaur', 1, 'Bulbasaur', 'Official artwork of Bulbasaur', 136),
  venusaur: entry('venusaur', 3, 'Venusaur', 'Official artwork of Venusaur', 136),
  charmander: entry('charmander', 4, 'Charmander', 'Official artwork of Charmander', 22),
  charizard: entry('charizard', 6, 'Charizard', 'Official artwork of Charizard', 22),
  squirtle: entry('squirtle', 7, 'Squirtle', 'Official artwork of Squirtle', 206),
  blastoise: entry('blastoise', 9, 'Blastoise', 'Official artwork of Blastoise', 206),
  chikorita: entry('chikorita', 152, 'Chikorita', 'Official artwork of Chikorita', 136),
  bayleef: entry('bayleef', 153, 'Bayleef', 'Official artwork of Bayleef', 136),
  meganium: entry('meganium', 154, 'Meganium', 'Official artwork of Meganium', 136),
  cyndaquil: entry('cyndaquil', 155, 'Cyndaquil', 'Official artwork of Cyndaquil', 22),
  typhlosion: entry('typhlosion', 157, 'Typhlosion', 'Official artwork of Typhlosion', 22),
  totodile: entry('totodile', 158, 'Totodile', 'Official artwork of Totodile', 206),
  feraligatr: entry('feraligatr', 160, 'Feraligatr', 'Official artwork of Feraligatr', 206),
  treecko: entry('treecko', 252, 'Treecko', 'Official artwork of Treecko', 136),
  sceptile: entry('sceptile', 254, 'Sceptile', 'Official artwork of Sceptile', 136),
  torchic: entry('torchic', 255, 'Torchic', 'Official artwork of Torchic', 22),
  combusken: entry('combusken', 256, 'Combusken', 'Official artwork of Combusken', 22),
  blaziken: entry('blaziken', 257, 'Blaziken', 'Official artwork of Blaziken', 22),
  mudkip: entry('mudkip', 258, 'Mudkip', 'Official artwork of Mudkip', 206),
  swampert: entry('swampert', 260, 'Swampert', 'Official artwork of Swampert', 206),
  turtwig: entry('turtwig', 387, 'Turtwig', 'Official artwork of Turtwig', 136),
  torterra: entry('torterra', 389, 'Torterra', 'Official artwork of Torterra', 136),
  chimchar: entry('chimchar', 390, 'Chimchar', 'Official artwork of Chimchar', 22),
  infernape: entry('infernape', 392, 'Infernape', 'Official artwork of Infernape', 22),
  piplup: entry('piplup', 393, 'Piplup', 'Official artwork of Piplup', 206),
  empoleon: entry('empoleon', 395, 'Empoleon', 'Official artwork of Empoleon', 206),
  chespin: entry('chespin', 650, 'Chespin', 'Official artwork of Chespin', 136),
  chesnaught: entry('chesnaught', 652, 'Chesnaught', 'Official artwork of Chesnaught', 136),
  fennekin: entry('fennekin', 653, 'Fennekin', 'Official artwork of Fennekin', 22),
  delphox: entry('delphox', 655, 'Delphox', 'Official artwork of Delphox', 22),
  froakie: entry('froakie', 656, 'Froakie', 'Official artwork of Froakie', 206),
  frogadier: entry('frogadier', 657, 'Frogadier', 'Official artwork of Frogadier', 206),
  greninja: entry('greninja', 658, 'Greninja', 'Official artwork of Greninja', 206),
  rowlet: entry('rowlet', 722, 'Rowlet', 'Official artwork of Rowlet', 136),
  decidueye: entry('decidueye', 724, 'Decidueye', 'Official artwork of Decidueye', 136),
  litten: entry('litten', 725, 'Litten', 'Official artwork of Litten', 22),
  incineroar: entry('incineroar', 727, 'Incineroar', 'Official artwork of Incineroar', 22),
  popplio: entry('popplio', 728, 'Popplio', 'Official artwork of Popplio', 206),
  primarina: entry('primarina', 730, 'Primarina', 'Official artwork of Primarina', 206),
  grookey: entry('grookey', 810, 'Grookey', 'Official artwork of Grookey', 136),
  rillaboom: entry('rillaboom', 812, 'Rillaboom', 'Official artwork of Rillaboom', 136),
  scorbunny: entry('scorbunny', 813, 'Scorbunny', 'Official artwork of Scorbunny', 22),
  cinderace: entry('cinderace', 815, 'Cinderace', 'Official artwork of Cinderace', 22),
  sobble: entry('sobble', 816, 'Sobble', 'Official artwork of Sobble', 206),
  inteleon: entry('inteleon', 818, 'Inteleon', 'Official artwork of Inteleon', 206),
  sprigatito: entry('sprigatito', 906, 'Sprigatito', 'Official artwork of Sprigatito', 136),
  meowscarada: entry('meowscarada', 908, 'Meowscarada', 'Official artwork of Meowscarada', 136),
  fuecoco: entry('fuecoco', 909, 'Fuecoco', 'Official artwork of Fuecoco', 22),
  skeledirge: entry('skeledirge', 911, 'Skeledirge', 'Official artwork of Skeledirge', 22),
  quaxly: entry('quaxly', 912, 'Quaxly', 'Official artwork of Quaxly', 206),
  quaquaval: entry('quaquaval', 914, 'Quaquaval', 'Official artwork of Quaquaval', 206),
  pidgeot: entry('pidgeot', 18, 'Pidgeot', 'Official artwork of Pidgeot', 38),
  magikarp: entry('magikarp', 129, 'Magikarp', 'Official artwork of Magikarp', 206),
  gyarados: entry('gyarados', 130, 'Gyarados', 'Official artwork of Gyarados', 206),
  lapras: entry('lapras', 131, 'Lapras', 'Official artwork of Lapras', 206),
  eevee: entry('eevee', 133, 'Eevee', 'Official artwork of Eevee', 38),
  snorlax: entry('snorlax', 143, 'Snorlax', 'Official artwork of Snorlax', 38),
  dratini: entry('dratini', 147, 'Dratini', 'Official artwork of Dratini', 248),
  quilava: entry('quilava', 156, 'Quilava', 'Official artwork of Quilava', 22),
  mareep: entry('mareep', 179, 'Mareep', 'Official artwork of Mareep', 48),
  sudowoodo: entry('sudowoodo', 185, 'Sudowoodo', 'Official artwork of Sudowoodo', 40),
  wooper: entry('wooper', 194, 'Wooper', 'Official artwork of Wooper', 206),
  steelix: entry('steelix', 208, 'Steelix', 'Official artwork of Steelix', 212),
  heracross: entry('heracross', 214, 'Heracross', 'Official artwork of Heracross', 96),
  slugma: entry('slugma', 218, 'Slugma', 'Official artwork of Slugma', 22),
  houndoom: entry('houndoom', 229, 'Houndoom', 'Official artwork of Houndoom', 262),
  tyrogue: entry('tyrogue', 236, 'Tyrogue', 'Official artwork of Tyrogue', 14),
  miltank: entry('miltank', 241, 'Miltank', 'Official artwork of Miltank', 38),
  taillow: entry('taillow', 276, 'Taillow', 'Official artwork of Taillow', 38),
  gardevoir: entry('gardevoir', 282, 'Gardevoir', 'Official artwork of Gardevoir', 326),
  salamence: entry('salamence', 373, 'Salamence', 'Official artwork of Salamence', 248),
  metagross: entry('metagross', 376, 'Metagross', 'Official artwork of Metagross', 212),
  pachirisu: entry('pachirisu', 417, 'Pachirisu', 'Official artwork of Pachirisu', 48),
  happiny: entry('happiny', 440, 'Happiny', 'Official artwork of Happiny', 38),
  spiritomb: entry('spiritomb', 442, 'Spiritomb', 'Official artwork of Spiritomb', 270),
  gible: entry('gible', 443, 'Gible', 'Official artwork of Gible', 248),
  garchomp: entry('garchomp', 445, 'Garchomp', 'Official artwork of Garchomp', 248),
  riolu: entry('riolu', 447, 'Riolu', 'Official artwork of Riolu', 14),
  magnezone: entry('magnezone', 462, 'Magnezone', 'Official artwork of Magnezone', 48),
  togekiss: entry('togekiss', 468, 'Togekiss', 'Official artwork of Togekiss', 334),
  mamoswine: entry('mamoswine', 473, 'Mamoswine', 'Official artwork of Mamoswine', 192),
  rotom: entry('rotom', 479, 'Rotom', 'Official artwork of Rotom', 48),
  musharna: entry('musharna', 518, 'Musharna', 'Official artwork of Musharna', 326),
  krookodile: entry('krookodile', 553, 'Krookodile', 'Official artwork of Krookodile', 32),
  crustle: entry('crustle', 558, 'Crustle', 'Official artwork of Crustle', 96),
  zorua: entry('zorua', 570, 'Zorua', 'Official artwork of Zorua', 262),
  cinccino: entry('cinccino', 573, 'Cinccino', 'Official artwork of Cinccino', 38),
  reuniclus: entry('reuniclus', 579, 'Reuniclus', 'Official artwork of Reuniclus', 326),
  deerling: entry('deerling', 585, 'Deerling', 'Official artwork of Deerling', 38),
  klinklang: entry('klinklang', 601, 'Klinklang', 'Official artwork of Klinklang', 212),
  eelektross: entry('eelektross', 604, 'Eelektross', 'Official artwork of Eelektross', 48),
  chandelure: entry('chandelure', 609, 'Chandelure', 'Official artwork of Chandelure', 270),
  mienshao: entry('mienshao', 620, 'Mienshao', 'Official artwork of Mienshao', 14),
  bisharp: entry('bisharp', 625, 'Bisharp', 'Official artwork of Bisharp', 262),
  braviary: entry('braviary', 628, 'Braviary', 'Official artwork of Braviary', 38),
  mandibuzz: entry('mandibuzz', 630, 'Mandibuzz', 'Official artwork of Mandibuzz', 262),
  larvesta: entry('larvesta', 636, 'Larvesta', 'Official artwork of Larvesta', 96),
  aegislash: entry('aegislash', 681, 'Aegislash', 'Official artwork of Aegislash', 212),
  mimikyu: entry('mimikyu', 778, 'Mimikyu', 'Official artwork of Mimikyu', 270),
  runerigus: entry('runerigus', 867, 'Runerigus', 'Official artwork of Runerigus', 32),
  dragapult: entry('dragapult', 887, 'Dragapult', 'Official artwork of Dragapult', 248),
  tinkaton: entry('tinkaton', 959, 'Tinkaton', 'Official artwork of Tinkaton', 334),
  annihilape: entry('annihilape', 979, 'Annihilape', 'Official artwork of Annihilape', 14),
  kingambit: entry('kingambit', 983, 'Kingambit', 'Official artwork of Kingambit', 262),
  baxcalibur: entry('baxcalibur', 998, 'Baxcalibur', 'Official artwork of Baxcalibur', 248),
  raichu: entry('raichu', 26, 'Raichu', 'Official artwork of Raichu', 44),
  arcanine: entry('arcanine', 59, 'Arcanine', 'Official artwork of Arcanine', 22),
  alakazam: entry('alakazam', 65, 'Alakazam', 'Official artwork of Alakazam', 324),
  starmie: entry('starmie', 121, 'Starmie', 'Official artwork of Starmie', 274),
  mawile: entry('mawile', 303, 'Mawile', 'Official artwork of Mawile', 212),
  glalie: entry('glalie', 362, 'Glalie', 'Official artwork of Glalie', 194),
  roserade: entry('roserade', 407, 'Roserade', 'Official artwork of Roserade', 138),
  cranidos: entry('cranidos', 408, 'Cranidos', 'Official artwork of Cranidos', 214),
  weavile: entry('weavile', 461, 'Weavile', 'Official artwork of Weavile', 266),
};

export const BOSS_ACE_ART: Readonly<Record<string, EditorialArtEntry>> = {
  cheren: EDITORIAL_ART_CATALOG.stoutland,
  roxie: EDITORIAL_ART_CATALOG.scolipede,
  burgh: EDITORIAL_ART_CATALOG.scizor,
  elesa: EDITORIAL_ART_CATALOG.zebstrika,
  clay: EDITORIAL_ART_CATALOG.excadrill,
  skyla: EDITORIAL_ART_CATALOG.swanna,
  drayden: EDITORIAL_ART_CATALOG.haxorus,
  marlon: EDITORIAL_ART_CATALOG.jellicent,
  colress: EDITORIAL_ART_CATALOG.klinklang,
  ghetsis: EDITORIAL_ART_CATALOG.hydreigon,
  shauntal: EDITORIAL_ART_CATALOG.chandelure,
  grimsley: EDITORIAL_ART_CATALOG.bisharp,
  caitlin: EDITORIAL_ART_CATALOG.reuniclus,
  marshal: EDITORIAL_ART_CATALOG.mienshao,
  iris: EDITORIAL_ART_CATALOG.haxorus,
  falkner: EDITORIAL_ART_CATALOG.pidgeot,
  bugsy: EDITORIAL_ART_CATALOG.scizor,
  whitney: EDITORIAL_ART_CATALOG.miltank,
  morty: EDITORIAL_ART_CATALOG.gengar,
  chuck: EDITORIAL_ART_CATALOG.lucario,
  jasmine: EDITORIAL_ART_CATALOG.steelix,
  pryce: EDITORIAL_ART_CATALOG.mamoswine,
  clair: EDITORIAL_ART_CATALOG.kingdra,
  will: EDITORIAL_ART_CATALOG.gardevoir,
  koga: EDITORIAL_ART_CATALOG.scolipede,
  bruno: EDITORIAL_ART_CATALOG.heracross,
  karen: EDITORIAL_ART_CATALOG.houndoom,
  lance: EDITORIAL_ART_CATALOG.dragonite,
  red: EDITORIAL_ART_CATALOG.pikachu,
  cynthia: EDITORIAL_ART_CATALOG.garchomp,
  steven: EDITORIAL_ART_CATALOG.metagross,
  diantha: EDITORIAL_ART_CATALOG.gardevoir,
  leon: EDITORIAL_ART_CATALOG.charizard,
  misty: EDITORIAL_ART_CATALOG.starmie,
  'lt-surge': EDITORIAL_ART_CATALOG.raichu,
  brock: EDITORIAL_ART_CATALOG.tyranitar,
  erika: EDITORIAL_ART_CATALOG.venusaur,
  janine: EDITORIAL_ART_CATALOG.gengar,
  sabrina: EDITORIAL_ART_CATALOG.alakazam,
  blaine: EDITORIAL_ART_CATALOG.arcanine,
  blue: EDITORIAL_ART_CATALOG.pidgeot,
  roark: EDITORIAL_ART_CATALOG.cranidos,
  gardenia: EDITORIAL_ART_CATALOG.roserade,
  fantina: EDITORIAL_ART_CATALOG.gengar,
  maylene: EDITORIAL_ART_CATALOG.lucario,
  'crasher-wake': EDITORIAL_ART_CATALOG.swampert,
  byron: EDITORIAL_ART_CATALOG.mawile,
  candice: EDITORIAL_ART_CATALOG.glalie,
  volkner: EDITORIAL_ART_CATALOG.raichu,
  aaron: EDITORIAL_ART_CATALOG.scizor,
  bertha: EDITORIAL_ART_CATALOG.excadrill,
  flint: EDITORIAL_ART_CATALOG.blaziken,
  lucian: EDITORIAL_ART_CATALOG.alakazam,
  mars: EDITORIAL_ART_CATALOG.weavile,
  jupiter: EDITORIAL_ART_CATALOG.weavile,
  saturn: EDITORIAL_ART_CATALOG.weavile,
  korrina: EDITORIAL_ART_CATALOG.lucario,
  lysandre: EDITORIAL_ART_CATALOG.gyarados,
  cyrus: EDITORIAL_ART_CATALOG['giratina-origin'],
};

export const ART_BY_NATIONAL_DEX: Readonly<Record<number, EditorialArtEntry>> = {
  1: EDITORIAL_ART_CATALOG.bulbasaur,
  3: EDITORIAL_ART_CATALOG.venusaur,
  4: EDITORIAL_ART_CATALOG.charmander,
  6: EDITORIAL_ART_CATALOG.charizard,
  7: EDITORIAL_ART_CATALOG.squirtle,
  9: EDITORIAL_ART_CATALOG.blastoise,
  18: EDITORIAL_ART_CATALOG.pidgeot,
  25: EDITORIAL_ART_CATALOG.pikachu,
  26: EDITORIAL_ART_CATALOG.raichu,
  59: EDITORIAL_ART_CATALOG.arcanine,
  65: EDITORIAL_ART_CATALOG.alakazam,
  94: EDITORIAL_ART_CATALOG.gengar,
  121: EDITORIAL_ART_CATALOG.starmie,
  129: EDITORIAL_ART_CATALOG.magikarp,
  130: EDITORIAL_ART_CATALOG.gyarados,
  131: EDITORIAL_ART_CATALOG.lapras,
  133: EDITORIAL_ART_CATALOG.eevee,
  143: EDITORIAL_ART_CATALOG.snorlax,
  144: EDITORIAL_ART_CATALOG.articuno,
  145: EDITORIAL_ART_CATALOG.zapdos,
  146: EDITORIAL_ART_CATALOG.moltres,
  147: EDITORIAL_ART_CATALOG.dratini,
  149: EDITORIAL_ART_CATALOG.dragonite,
  150: EDITORIAL_ART_CATALOG.mewtwo,
  151: EDITORIAL_ART_CATALOG.mew,
  152: EDITORIAL_ART_CATALOG.chikorita,
  153: EDITORIAL_ART_CATALOG.bayleef,
  154: EDITORIAL_ART_CATALOG.meganium,
  155: EDITORIAL_ART_CATALOG.cyndaquil,
  156: EDITORIAL_ART_CATALOG.quilava,
  157: EDITORIAL_ART_CATALOG.typhlosion,
  158: EDITORIAL_ART_CATALOG.totodile,
  160: EDITORIAL_ART_CATALOG.feraligatr,
  179: EDITORIAL_ART_CATALOG.mareep,
  181: EDITORIAL_ART_CATALOG.ampharos,
  185: EDITORIAL_ART_CATALOG.sudowoodo,
  194: EDITORIAL_ART_CATALOG.wooper,
  208: EDITORIAL_ART_CATALOG.steelix,
  212: EDITORIAL_ART_CATALOG.scizor,
  214: EDITORIAL_ART_CATALOG.heracross,
  218: EDITORIAL_ART_CATALOG.slugma,
  229: EDITORIAL_ART_CATALOG.houndoom,
  230: EDITORIAL_ART_CATALOG.kingdra,
  236: EDITORIAL_ART_CATALOG.tyrogue,
  241: EDITORIAL_ART_CATALOG.miltank,
  243: EDITORIAL_ART_CATALOG.raikou,
  244: EDITORIAL_ART_CATALOG.entei,
  245: EDITORIAL_ART_CATALOG.suicune,
  248: EDITORIAL_ART_CATALOG.tyranitar,
  249: EDITORIAL_ART_CATALOG.lugia,
  250: EDITORIAL_ART_CATALOG['ho-oh'],
  251: EDITORIAL_ART_CATALOG.celebi,
  252: EDITORIAL_ART_CATALOG.treecko,
  254: EDITORIAL_ART_CATALOG.sceptile,
  255: EDITORIAL_ART_CATALOG.torchic,
  256: EDITORIAL_ART_CATALOG.combusken,
  257: EDITORIAL_ART_CATALOG.blaziken,
  258: EDITORIAL_ART_CATALOG.mudkip,
  260: EDITORIAL_ART_CATALOG.swampert,
  276: EDITORIAL_ART_CATALOG.taillow,
  282: EDITORIAL_ART_CATALOG.gardevoir,
  303: EDITORIAL_ART_CATALOG.mawile,
  362: EDITORIAL_ART_CATALOG.glalie,
  373: EDITORIAL_ART_CATALOG.salamence,
  376: EDITORIAL_ART_CATALOG.metagross,
  377: EDITORIAL_ART_CATALOG.regirock,
  378: EDITORIAL_ART_CATALOG.regice,
  379: EDITORIAL_ART_CATALOG.registeel,
  380: EDITORIAL_ART_CATALOG.latias,
  381: EDITORIAL_ART_CATALOG.latios,
  382: EDITORIAL_ART_CATALOG.kyogre,
  383: EDITORIAL_ART_CATALOG.groudon,
  384: EDITORIAL_ART_CATALOG.rayquaza,
  385: EDITORIAL_ART_CATALOG.jirachi,
  386: EDITORIAL_ART_CATALOG.deoxys,
  387: EDITORIAL_ART_CATALOG.turtwig,
  389: EDITORIAL_ART_CATALOG.torterra,
  390: EDITORIAL_ART_CATALOG.chimchar,
  392: EDITORIAL_ART_CATALOG.infernape,
  393: EDITORIAL_ART_CATALOG.piplup,
  395: EDITORIAL_ART_CATALOG.empoleon,
  407: EDITORIAL_ART_CATALOG.roserade,
  408: EDITORIAL_ART_CATALOG.cranidos,
  417: EDITORIAL_ART_CATALOG.pachirisu,
  440: EDITORIAL_ART_CATALOG.happiny,
  442: EDITORIAL_ART_CATALOG.spiritomb,
  443: EDITORIAL_ART_CATALOG.gible,
  445: EDITORIAL_ART_CATALOG.garchomp,
  447: EDITORIAL_ART_CATALOG.riolu,
  448: EDITORIAL_ART_CATALOG.lucario,
  461: EDITORIAL_ART_CATALOG.weavile,
  462: EDITORIAL_ART_CATALOG.magnezone,
  468: EDITORIAL_ART_CATALOG.togekiss,
  473: EDITORIAL_ART_CATALOG.mamoswine,
  479: EDITORIAL_ART_CATALOG.rotom,
  480: EDITORIAL_ART_CATALOG.uxie,
  481: EDITORIAL_ART_CATALOG.mesprit,
  482: EDITORIAL_ART_CATALOG.azelf,
  483: EDITORIAL_ART_CATALOG.dialga,
  484: EDITORIAL_ART_CATALOG.palkia,
  485: EDITORIAL_ART_CATALOG.heatran,
  486: EDITORIAL_ART_CATALOG.regigigas,
  487: EDITORIAL_ART_CATALOG.giratina,
  488: EDITORIAL_ART_CATALOG.cresselia,
  489: EDITORIAL_ART_CATALOG.phione,
  490: EDITORIAL_ART_CATALOG.manaphy,
  491: EDITORIAL_ART_CATALOG.darkrai,
  492: EDITORIAL_ART_CATALOG.shaymin,
  493: EDITORIAL_ART_CATALOG.arceus,
  494: EDITORIAL_ART_CATALOG.victini,
  495: EDITORIAL_ART_CATALOG.snivy,
  496: EDITORIAL_ART_CATALOG.servine,
  497: EDITORIAL_ART_CATALOG.serperior,
  498: EDITORIAL_ART_CATALOG.tepig,
  499: EDITORIAL_ART_CATALOG.pignite,
  500: EDITORIAL_ART_CATALOG.emboar,
  501: EDITORIAL_ART_CATALOG.oshawott,
  502: EDITORIAL_ART_CATALOG.dewott,
  503: EDITORIAL_ART_CATALOG.samurott,
  508: EDITORIAL_ART_CATALOG.stoutland,
  518: EDITORIAL_ART_CATALOG.musharna,
  523: EDITORIAL_ART_CATALOG.zebstrika,
  530: EDITORIAL_ART_CATALOG.excadrill,
  542: EDITORIAL_ART_CATALOG.leavanny,
  545: EDITORIAL_ART_CATALOG.scolipede,
  553: EDITORIAL_ART_CATALOG.krookodile,
  558: EDITORIAL_ART_CATALOG.crustle,
  570: EDITORIAL_ART_CATALOG.zorua,
  571: EDITORIAL_ART_CATALOG.zoroark,
  573: EDITORIAL_ART_CATALOG.cinccino,
  579: EDITORIAL_ART_CATALOG.reuniclus,
  581: EDITORIAL_ART_CATALOG.swanna,
  585: EDITORIAL_ART_CATALOG.deerling,
  593: EDITORIAL_ART_CATALOG.jellicent,
  601: EDITORIAL_ART_CATALOG.klinklang,
  604: EDITORIAL_ART_CATALOG.eelektross,
  609: EDITORIAL_ART_CATALOG.chandelure,
  612: EDITORIAL_ART_CATALOG.haxorus,
  620: EDITORIAL_ART_CATALOG.mienshao,
  625: EDITORIAL_ART_CATALOG.bisharp,
  628: EDITORIAL_ART_CATALOG.braviary,
  630: EDITORIAL_ART_CATALOG.mandibuzz,
  635: EDITORIAL_ART_CATALOG.hydreigon,
  636: EDITORIAL_ART_CATALOG.larvesta,
  637: EDITORIAL_ART_CATALOG.volcarona,
  638: EDITORIAL_ART_CATALOG.cobalion,
  639: EDITORIAL_ART_CATALOG.terrakion,
  640: EDITORIAL_ART_CATALOG.virizion,
  641: EDITORIAL_ART_CATALOG.tornadus,
  642: EDITORIAL_ART_CATALOG.thundurus,
  643: EDITORIAL_ART_CATALOG.reshiram,
  644: EDITORIAL_ART_CATALOG.zekrom,
  645: EDITORIAL_ART_CATALOG.landorus,
  646: EDITORIAL_ART_CATALOG.kyurem,
  647: EDITORIAL_ART_CATALOG.keldeo,
  648: EDITORIAL_ART_CATALOG.meloetta,
  649: EDITORIAL_ART_CATALOG.genesect,
  650: EDITORIAL_ART_CATALOG.chespin,
  652: EDITORIAL_ART_CATALOG.chesnaught,
  653: EDITORIAL_ART_CATALOG.fennekin,
  655: EDITORIAL_ART_CATALOG.delphox,
  656: EDITORIAL_ART_CATALOG.froakie,
  657: EDITORIAL_ART_CATALOG.frogadier,
  658: EDITORIAL_ART_CATALOG.greninja,
  681: EDITORIAL_ART_CATALOG.aegislash,
  716: EDITORIAL_ART_CATALOG.xerneas,
  717: EDITORIAL_ART_CATALOG.yveltal,
  718: EDITORIAL_ART_CATALOG.zygarde,
  719: EDITORIAL_ART_CATALOG.diancie,
  720: EDITORIAL_ART_CATALOG.hoopa,
  721: EDITORIAL_ART_CATALOG.volcanion,
  722: EDITORIAL_ART_CATALOG.rowlet,
  724: EDITORIAL_ART_CATALOG.decidueye,
  725: EDITORIAL_ART_CATALOG.litten,
  727: EDITORIAL_ART_CATALOG.incineroar,
  728: EDITORIAL_ART_CATALOG.popplio,
  730: EDITORIAL_ART_CATALOG.primarina,
  772: EDITORIAL_ART_CATALOG['type-null'],
  773: EDITORIAL_ART_CATALOG.silvally,
  778: EDITORIAL_ART_CATALOG.mimikyu,
  785: EDITORIAL_ART_CATALOG['tapu-koko'],
  786: EDITORIAL_ART_CATALOG['tapu-lele'],
  787: EDITORIAL_ART_CATALOG['tapu-bulu'],
  788: EDITORIAL_ART_CATALOG['tapu-fini'],
  789: EDITORIAL_ART_CATALOG.cosmog,
  790: EDITORIAL_ART_CATALOG.cosmoem,
  791: EDITORIAL_ART_CATALOG.solgaleo,
  792: EDITORIAL_ART_CATALOG.lunala,
  793: EDITORIAL_ART_CATALOG.nihilego,
  794: EDITORIAL_ART_CATALOG.buzzwole,
  795: EDITORIAL_ART_CATALOG.pheromosa,
  796: EDITORIAL_ART_CATALOG.xurkitree,
  797: EDITORIAL_ART_CATALOG.celesteela,
  798: EDITORIAL_ART_CATALOG.kartana,
  799: EDITORIAL_ART_CATALOG.guzzlord,
  800: EDITORIAL_ART_CATALOG.necrozma,
  801: EDITORIAL_ART_CATALOG.magearna,
  802: EDITORIAL_ART_CATALOG.marshadow,
  803: EDITORIAL_ART_CATALOG.poipole,
  804: EDITORIAL_ART_CATALOG.naganadel,
  805: EDITORIAL_ART_CATALOG.stakataka,
  806: EDITORIAL_ART_CATALOG.blacephalon,
  807: EDITORIAL_ART_CATALOG.zeraora,
  808: EDITORIAL_ART_CATALOG.meltan,
  809: EDITORIAL_ART_CATALOG.melmetal,
  810: EDITORIAL_ART_CATALOG.grookey,
  812: EDITORIAL_ART_CATALOG.rillaboom,
  813: EDITORIAL_ART_CATALOG.scorbunny,
  815: EDITORIAL_ART_CATALOG.cinderace,
  816: EDITORIAL_ART_CATALOG.sobble,
  818: EDITORIAL_ART_CATALOG.inteleon,
  867: EDITORIAL_ART_CATALOG.runerigus,
  887: EDITORIAL_ART_CATALOG.dragapult,
  888: EDITORIAL_ART_CATALOG.zacian,
  889: EDITORIAL_ART_CATALOG.zamazenta,
  890: EDITORIAL_ART_CATALOG.eternatus,
  891: EDITORIAL_ART_CATALOG.kubfu,
  892: EDITORIAL_ART_CATALOG.urshifu,
  893: EDITORIAL_ART_CATALOG.zarude,
  894: EDITORIAL_ART_CATALOG.regieleki,
  895: EDITORIAL_ART_CATALOG.regidrago,
  896: EDITORIAL_ART_CATALOG.glastrier,
  897: EDITORIAL_ART_CATALOG.spectrier,
  898: EDITORIAL_ART_CATALOG.calyrex,
  905: EDITORIAL_ART_CATALOG.enamorus,
  906: EDITORIAL_ART_CATALOG.sprigatito,
  908: EDITORIAL_ART_CATALOG.meowscarada,
  909: EDITORIAL_ART_CATALOG.fuecoco,
  911: EDITORIAL_ART_CATALOG.skeledirge,
  912: EDITORIAL_ART_CATALOG.quaxly,
  914: EDITORIAL_ART_CATALOG.quaquaval,
  959: EDITORIAL_ART_CATALOG.tinkaton,
  979: EDITORIAL_ART_CATALOG.annihilape,
  983: EDITORIAL_ART_CATALOG.kingambit,
  998: EDITORIAL_ART_CATALOG.baxcalibur,
  1001: EDITORIAL_ART_CATALOG['wo-chien'],
  1002: EDITORIAL_ART_CATALOG['chien-pao'],
  1003: EDITORIAL_ART_CATALOG['ting-lu'],
  1004: EDITORIAL_ART_CATALOG['chi-yu'],
  1007: EDITORIAL_ART_CATALOG.koraidon,
  1008: EDITORIAL_ART_CATALOG.miraidon,
  1009: EDITORIAL_ART_CATALOG['walking-wake'],
  1010: EDITORIAL_ART_CATALOG['iron-leaves'],
  1014: EDITORIAL_ART_CATALOG.okidogi,
  1015: EDITORIAL_ART_CATALOG.munkidori,
  1016: EDITORIAL_ART_CATALOG.fezandipiti,
  1017: EDITORIAL_ART_CATALOG.ogerpon,
  1020: EDITORIAL_ART_CATALOG['gouging-fire'],
  1021: EDITORIAL_ART_CATALOG['raging-bolt'],
  1022: EDITORIAL_ART_CATALOG['iron-boulder'],
  1023: EDITORIAL_ART_CATALOG['iron-crown'],
  1024: EDITORIAL_ART_CATALOG.terapagos,
  1025: EDITORIAL_ART_CATALOG.pecharunt,
  10_007: EDITORIAL_ART_CATALOG['giratina-origin'],
  10_022: EDITORIAL_ART_CATALOG['kyurem-black'],
  10_023: EDITORIAL_ART_CATALOG['kyurem-white'],
  10_061: EDITORIAL_ART_CATALOG['floette-eternal'],
  10_169: EDITORIAL_ART_CATALOG['articuno-galar'],
  10_170: EDITORIAL_ART_CATALOG['zapdos-galar'],
  10_171: EDITORIAL_ART_CATALOG['moltres-galar'],
};

type TrainerArtSlug =
  | 'iris-bw1'
  | 'n-bw1'
  | 'ghetsis-bw1'
  | 'cheren-bw1'
  | 'bianca-bw1'
  | 'elesa-bw1'
  | 'cheren'
  | 'roxie'
  | 'burgh'
  | 'elesa'
  | 'clay'
  | 'skyla'
  | 'drayden'
  | 'marlon'
  | 'shauntal'
  | 'grimsley'
  | 'caitlin'
  | 'marshal'
  | 'iris'
  | 'hugh'
  | 'colress'
  | 'ghetsis'
  | 'n'
  | 'bianca'
  | 'alder'
  | 'cynthia'
  | 'benga'
  | 'hilda'
  | 'hilbert'
  | 'rosa'
  | 'nate'
  | 'chili'
  | 'cilan'
  | 'cress'
  | 'lenora'
  | 'brycen'
  | 'ingo'
  | 'emmet'
  | 'zinzolin'
  | 'shadow-triad'
  | 'rood'
  | 'juniper'
  | 'falkner'
  | 'bugsy'
  | 'whitney'
  | 'morty'
  | 'chuck'
  | 'jasmine'
  | 'pryce'
  | 'clair'
  | 'will'
  | 'koga'
  | 'bruno'
  | 'karen'
  | 'lance'
  | 'silver'
  | 'lyra'
  | 'ethan'
  | 'kris'
  | 'eusine'
  | 'proton'
  | 'kimono-girl'
  | 'red'
  | 'blue'
  | 'brock'
  | 'misty'
  | 'lt-surge'
  | 'erika'
  | 'sabrina'
  | 'blaine'
  | 'janine'
  | 'giovanni'
  | 'oak'
  | 'wattson'
  | 'steven'
  | 'wallace'
  | 'may'
  | 'brendan'
  | 'dawn'
  | 'lucas'
  | 'barry'
  | 'crasher-wake'
  | 'cyrus'
  | 'roark'
  | 'gardenia'
  | 'fantina'
  | 'maylene'
  | 'byron'
  | 'candice'
  | 'volkner'
  | 'aaron'
  | 'bertha'
  | 'flint'
  | 'lucian'
  | 'mars'
  | 'jupiter'
  | 'saturn'
  | 'valerie'
  | 'clemont'
  | 'korrina'
  | 'diantha'
  | 'calem'
  | 'serena'
  | 'trevor'
  | 'shauna'
  | 'tierno'
  | 'lysandre'
  | 'xerosic'
  | 'aliana'
  | 'bryony'
  | 'mable'
  | 'az'
  | 'sycamore'
  | 'nita'
  | 'guzma'
  | 'plumeria'
  | 'gladion'
  | 'lusamine'
  | 'nessa'
  | 'leon'
  | 'iono'
  | 'plasma-grunt-m'
  | 'plasma-grunt-f'
  | 'worker'
  | 'school-kid-m'
  | 'school-kid-f'
  | 'biker'
  | 'beauty'
  | 'galactic-grunt-m'
  | 'rocket-grunt-m'
  | 'aether-employee-m'
  | 'gentleman'
  | 'ace-trainer-m'
  | 'ace-trainer-f'
  | 'veteran-m'
  | 'clerk-m';

type TrainerArtRegion = 'Unova' | 'Johto' | 'Kanto' | 'Hoenn' | 'Sinnoh' | 'Kalos' | 'Alola' | 'Galar' | 'Paldea';

interface TrainerArtEntry {
  readonly slug: TrainerArtSlug;
  readonly name: string;
  readonly title: string;
  readonly region: TrainerArtRegion;
  readonly accent: string;
  readonly width: number;
  readonly height: number;
}

export function actOnePortrait(slug: string): string {
  const original = slug + '-bw1';
  return hasTrainerPortrait(original) ? original : slug;
}

export function getTrainerArtUrl(slug: string): string {
  return `${getAssetBaseUrl()}art/trainers/${slug}.webp`;
}

function trainerEntry(
  slug: TrainerArtSlug,
  name: string,
  title: string,
  region: TrainerArtEntry['region'],
  accent: string,
  width: number,
  height: number,
): TrainerArtEntry {
  return { slug, name, title, region, accent, width, height };
}

export const TRAINER_PORTRAIT_ART: Readonly<Record<string, TrainerArtEntry>> = {
  'elesa-bw1': trainerEntry('elesa-bw1', 'Elesa', 'Nimbasa City Gym Leader', 'Unova', '#eab308', 208, 360),
  'bianca-bw1': trainerEntry('bianca-bw1', 'Bianca', 'Unova Rival', 'Unova', '#f59e0b', 116, 360),
  'cheren-bw1': trainerEntry('cheren-bw1', 'Cheren', 'Unova Rival', 'Unova', '#64748b', 120, 360),
  'ghetsis-bw1': trainerEntry('ghetsis-bw1', 'Ghetsis', 'Team Plasma Leader', 'Unova', '#15803d', 194, 360),
  'n-bw1': trainerEntry('n-bw1', 'N', 'Team Plasma King', 'Unova', '#10b981', 234, 360),
  'iris-bw1': trainerEntry('iris-bw1', 'Iris', 'Opelucid City Gym Leader', 'Unova', '#d946ef', 360, 331),
  cheren: trainerEntry('cheren', 'Cheren', 'Aspertia City Gym Leader', 'Unova', '#64748b', 141, 360),
  roxie: trainerEntry('roxie', 'Roxie', 'Virbank City Gym Leader', 'Unova', '#9333ea', 318, 360),
  burgh: trainerEntry('burgh', 'Burgh', 'Castelia City Gym Leader', 'Unova', '#65a30d', 227, 360),
  elesa: trainerEntry('elesa', 'Elesa', 'Nimbasa City Gym Leader', 'Unova', '#eab308', 259, 360),
  clay: trainerEntry('clay', 'Clay', 'Driftveil City Gym Leader', 'Unova', '#b45309', 239, 360),
  skyla: trainerEntry('skyla', 'Skyla', 'Mistralton City Gym Leader', 'Unova', '#0284c7', 222, 356),
  drayden: trainerEntry('drayden', 'Drayden', 'Opelucid City Gym Leader', 'Unova', '#4f46e5', 197, 360),
  marlon: trainerEntry('marlon', 'Marlon', 'Humilau City Gym Leader', 'Unova', '#0891b2', 190, 360),
  shauntal: trainerEntry('shauntal', 'Shauntal', 'Unova Elite Four', 'Unova', '#7e22ce', 176, 360),
  grimsley: trainerEntry('grimsley', 'Grimsley', 'Unova Elite Four', 'Unova', '#3f3f46', 171, 360),
  caitlin: trainerEntry('caitlin', 'Caitlin', 'Unova Elite Four', 'Unova', '#ec4899', 360, 255),
  marshal: trainerEntry('marshal', 'Marshal', 'Unova Elite Four', 'Unova', '#ea580c', 254, 360),
  iris: trainerEntry('iris', 'Iris', 'Unova League Champion', 'Unova', '#d946ef', 354, 360),
  hugh: trainerEntry('hugh', 'Hugh', 'Unova Rival', 'Unova', '#2563eb', 142, 360),
  colress: trainerEntry('colress', 'Colress', 'Team Plasma Scientist', 'Unova', '#0ea5e9', 242, 360),
  ghetsis: trainerEntry('ghetsis', 'Ghetsis', 'Team Plasma Leader', 'Unova', '#15803d', 220, 360),
  n: trainerEntry('n', 'N', 'Former Team Plasma King', 'Unova', '#10b981', 230, 360),
  bianca: trainerEntry('bianca', 'Bianca', "Professor Juniper's Assistant", 'Unova', '#f59e0b', 169, 360),
  alder: trainerEntry('alder', 'Alder', 'Former Unova Champion', 'Unova', '#dc2626', 231, 360),
  cynthia: trainerEntry('cynthia', 'Cynthia', 'Sinnoh League Champion', 'Sinnoh', '#475569', 183, 360),
  benga: trainerEntry('benga', 'Benga', 'Black Tower & White Treehollow Boss', 'Unova', '#f97316', 301, 360),
  hilda: trainerEntry('hilda', 'Hilda', 'Unova Original Heroine', 'Unova', '#e11d48', 171, 360),
  hilbert: trainerEntry('hilbert', 'Hilbert', 'Unova Original Hero', 'Unova', '#1d4ed8', 155, 360),
  rosa: trainerEntry('rosa', 'Rosa', 'Unova Sequel Heroine', 'Unova', '#e11d48', 148, 360),
  nate: trainerEntry('nate', 'Nate', 'Unova Sequel Hero', 'Unova', '#2563eb', 169, 360),
  chili: trainerEntry('chili', 'Chili', 'Striaton Trio Fire Specialist', 'Unova', '#ef4444', 237, 360),
  cilan: trainerEntry('cilan', 'Cilan', 'Striaton Trio Grass Specialist', 'Unova', '#22c55e', 131, 360),
  cress: trainerEntry('cress', 'Cress', 'Striaton Trio Water Specialist', 'Unova', '#3b82f6', 198, 360),
  lenora: trainerEntry('lenora', 'Lenora', 'Nacrene City Museum Director', 'Unova', '#a16207', 184, 360),
  brycen: trainerEntry('brycen', 'Brycen', 'Icirrus Ice Master & Film Star', 'Unova', '#06b6d4', 175, 360),
  ingo: trainerEntry('ingo', 'Ingo', 'Battle Subway Boss', 'Unova', '#334155', 216, 360),
  emmet: trainerEntry('emmet', 'Emmet', 'Battle Subway Boss', 'Unova', '#64748b', 217, 360),
  zinzolin: trainerEntry('zinzolin', 'Zinzolin', 'Neo Team Plasma Sage', 'Unova', '#4338ca', 223, 360),
  'shadow-triad': trainerEntry('shadow-triad', 'Shadow Triad', 'Team Plasma Ninja', 'Unova', '#1e293b', 232, 360),
  rood: trainerEntry('rood', 'Rood', 'Former Team Plasma Sage', 'Unova', '#b91c1c', 360, 327),
  juniper: trainerEntry('juniper', 'Professor Juniper', 'Unova Pokemon Professor', 'Unova', '#16a34a', 150, 360),
  falkner: trainerEntry('falkner', 'Falkner', 'Violet City Gym Leader', 'Johto', '#38bdf8', 221, 360),
  bugsy: trainerEntry('bugsy', 'Bugsy', 'Azalea Town Gym Leader', 'Johto', '#84cc16', 195, 360),
  whitney: trainerEntry('whitney', 'Whitney', 'Goldenrod City Gym Leader', 'Johto', '#f472b6', 244, 360),
  morty: trainerEntry('morty', 'Morty', 'Ecruteak City Gym Leader', 'Johto', '#6d28d9', 192, 360),
  chuck: trainerEntry('chuck', 'Chuck', 'Cianwood City Gym Leader', 'Johto', '#c2410c', 298, 360),
  jasmine: trainerEntry('jasmine', 'Jasmine', 'Olivine City Gym Leader', 'Johto', '#64748b', 172, 360),
  pryce: trainerEntry('pryce', 'Pryce', 'Mahogany Town Gym Leader', 'Johto', '#06b6d4', 156, 360),
  clair: trainerEntry('clair', 'Clair', 'Blackthorn City Gym Leader', 'Johto', '#2563eb', 252, 360),
  will: trainerEntry('will', 'Will', 'Indigo Plateau Elite Four', 'Johto', '#c026d3', 196, 360),
  koga: trainerEntry('koga', 'Koga', 'Indigo Plateau Elite Four', 'Johto', '#7c3aed', 211, 360),
  bruno: trainerEntry('bruno', 'Bruno', 'Indigo Plateau Elite Four', 'Johto', '#b91c1c', 329, 360),
  karen: trainerEntry('karen', 'Karen', 'Indigo Plateau Elite Four', 'Johto', '#334155', 158, 360),
  lance: trainerEntry('lance', 'Lance', 'Indigo Plateau Champion', 'Johto', '#9f1239', 220, 360),
  silver: trainerEntry('silver', 'Silver', 'Johto Rival', 'Johto', '#b91c1c', 130, 360),
  lyra: trainerEntry('lyra', 'Lyra', 'Johto Friendly Rival', 'Johto', '#e11d48', 194, 360),
  ethan: trainerEntry('ethan', 'Ethan', 'Johto Hero', 'Johto', '#dc2626', 174, 360),
  kris: trainerEntry('kris', 'Kris', 'Johto Crystal Heroine', 'Johto', '#0284c7', 202, 360),
  eusine: trainerEntry('eusine', 'Eusine', 'Suicune Seeker', 'Johto', '#7c3aed', 182, 360),
  proton: trainerEntry('proton', 'Proton', 'Team Rocket Executive', 'Johto', '#16a34a', 207, 360),
  'kimono-girl': trainerEntry(
    'kimono-girl',
    'Kimono Girl',
    'Ecruteak Bell Tower Ritual Dancer',
    'Johto',
    '#db2777',
    202,
    360,
  ),
  red: trainerEntry('red', 'Red', 'Mt. Silver Living Legend', 'Kanto', '#dc2626', 170, 360),
  blue: trainerEntry('blue', 'Blue', 'Viridian City Gym Leader', 'Kanto', '#1d4ed8', 151, 360),
  brock: trainerEntry('brock', 'Brock', 'Pewter City Gym Leader', 'Kanto', '#92400e', 128, 360),
  misty: trainerEntry('misty', 'Misty', 'Cerulean City Gym Leader', 'Kanto', '#0ea5e9', 152, 360),
  'lt-surge': trainerEntry('lt-surge', 'Lt. Surge', 'Vermilion City Gym Leader', 'Kanto', '#eab308', 169, 360),
  erika: trainerEntry('erika', 'Erika', 'Celadon City Gym Leader', 'Kanto', '#16a34a', 129, 360),
  sabrina: trainerEntry('sabrina', 'Sabrina', 'Saffron City Gym Leader', 'Kanto', '#c026d3', 176, 360),
  blaine: trainerEntry('blaine', 'Blaine', 'Cinnabar Island Gym Leader', 'Kanto', '#ea580c', 167, 360),
  janine: trainerEntry('janine', 'Janine', 'Fuchsia City Gym Leader', 'Kanto', '#9333ea', 274, 360),
  giovanni: trainerEntry('giovanni', 'Giovanni', 'Team Rocket Boss', 'Kanto', '#334155', 171, 360),
  oak: trainerEntry('oak', 'Professor Oak', 'Kanto Pokemon Professor', 'Kanto', '#64748b', 205, 360),
  wattson: trainerEntry('wattson', 'Wattson', 'Mauville City Gym Leader', 'Hoenn', '#eab308', 194, 360),
  steven: trainerEntry('steven', 'Steven', 'Hoenn League Champion', 'Hoenn', '#64748b', 199, 360),
  wallace: trainerEntry('wallace', 'Wallace', 'Sootopolis Master & Champion', 'Hoenn', '#06b6d4', 267, 360),
  may: trainerEntry('may', 'May', 'Hoenn Heroine', 'Hoenn', '#ef4444', 139, 360),
  brendan: trainerEntry('brendan', 'Brendan', 'Hoenn Hero', 'Hoenn', '#dc2626', 145, 360),
  dawn: trainerEntry('dawn', 'Dawn', 'Twinleaf Town Trainer', 'Sinnoh', '#ec4899', 232, 360),
  lucas: trainerEntry('lucas', 'Lucas', 'Sandgem Town Trainer', 'Sinnoh', '#2563eb', 174, 360),
  barry: trainerEntry('barry', 'Barry', 'Sinnoh Rival', 'Sinnoh', '#f59e0b', 198, 360),
  'crasher-wake': trainerEntry(
    'crasher-wake',
    'Crasher Wake',
    'Pastoria City Gym Leader',
    'Sinnoh',
    '#0284c7',
    290,
    360,
  ),
  cyrus: trainerEntry('cyrus', 'Cyrus', 'Team Galactic Boss', 'Sinnoh', '#4f46e5', 146, 360),
  roark: trainerEntry('roark', 'Roark', 'Oreburgh City Gym Leader', 'Sinnoh', '#92400e', 162, 360),
  gardenia: trainerEntry('gardenia', 'Gardenia', 'Eterna City Gym Leader', 'Sinnoh', '#16a34a', 211, 360),
  fantina: trainerEntry('fantina', 'Fantina', 'Hearthome City Gym Leader', 'Sinnoh', '#7e22ce', 273, 360),
  maylene: trainerEntry('maylene', 'Maylene', 'Veilstone City Gym Leader', 'Sinnoh', '#ea580c', 280, 360),
  byron: trainerEntry('byron', 'Byron', 'Canalave City Gym Leader', 'Sinnoh', '#475569', 178, 360),
  candice: trainerEntry('candice', 'Candice', 'Snowpoint City Gym Leader', 'Sinnoh', '#06b6d4', 182, 360),
  volkner: trainerEntry('volkner', 'Volkner', 'Sunyshore City Gym Leader', 'Sinnoh', '#eab308', 188, 360),
  aaron: trainerEntry('aaron', 'Aaron', 'Sinnoh Elite Four', 'Sinnoh', '#65a30d', 248, 325),
  bertha: trainerEntry('bertha', 'Bertha', 'Sinnoh Elite Four', 'Sinnoh', '#b45309', 135, 360),
  flint: trainerEntry('flint', 'Flint', 'Sinnoh Elite Four', 'Sinnoh', '#dc2626', 163, 360),
  lucian: trainerEntry('lucian', 'Lucian', 'Sinnoh Elite Four', 'Sinnoh', '#c026d3', 259, 360),
  mars: trainerEntry('mars', 'Mars', 'Team Galactic Commander', 'Sinnoh', '#e11d48', 140, 360),
  jupiter: trainerEntry('jupiter', 'Jupiter', 'Team Galactic Commander', 'Sinnoh', '#9333ea', 105, 360),
  saturn: trainerEntry('saturn', 'Saturn', 'Team Galactic Commander', 'Sinnoh', '#0284c7', 116, 360),
  valerie: trainerEntry('valerie', 'Valerie', 'Laverre City Gym Leader', 'Kalos', '#ec4899', 360, 254),
  clemont: trainerEntry('clemont', 'Clemont', 'Lumiose City Gym Leader', 'Kalos', '#eab308', 259, 360),
  korrina: trainerEntry('korrina', 'Korrina', 'Shalour City Gym Leader', 'Kalos', '#ea580c', 294, 360),
  diantha: trainerEntry('diantha', 'Diantha', 'Kalos League Champion', 'Kalos', '#db2777', 223, 360),
  calem: trainerEntry('calem', 'Calem', 'Kalos Hero', 'Kalos', '#2563eb', 117, 360),
  serena: trainerEntry('serena', 'Serena', 'Kalos Heroine', 'Kalos', '#e11d48', 195, 360),
  trevor: trainerEntry('trevor', 'Trevor', 'Kalos Rival', 'Kalos', '#f97316', 143, 360),
  shauna: trainerEntry('shauna', 'Shauna', 'Kalos Rival', 'Kalos', '#f472b6', 160, 360),
  tierno: trainerEntry('tierno', 'Tierno', 'Kalos Rival', 'Kalos', '#0ea5e9', 229, 360),
  lysandre: trainerEntry('lysandre', 'Lysandre', 'Team Flare Boss', 'Kalos', '#dc2626', 131, 360),
  xerosic: trainerEntry('xerosic', 'Xerosic', 'Team Flare Head Scientist', 'Kalos', '#ea580c', 172, 360),
  aliana: trainerEntry('aliana', 'Aliana', 'Team Flare Admin', 'Kalos', '#ef4444', 232, 360),
  bryony: trainerEntry('bryony', 'Bryony', 'Team Flare Admin', 'Kalos', '#10b981', 154, 360),
  mable: trainerEntry('mable', 'Mable', 'Team Flare Admin', 'Kalos', '#3b82f6', 360, 293),
  az: trainerEntry('az', 'AZ', 'Ancient King of Kalos', 'Kalos', '#6366f1', 265, 360),
  sycamore: trainerEntry('sycamore', 'Professor Sycamore', 'Kalos Pokemon Professor', 'Kalos', '#1d4ed8', 232, 360),
  nita: trainerEntry('nita', 'Nita', 'Battle Maison Chatelaine', 'Kalos', '#f59e0b', 271, 360),
  guzma: trainerEntry('guzma', 'Guzma', 'Team Skull Boss', 'Alola', '#65a30d', 191, 360),
  plumeria: trainerEntry('plumeria', 'Plumeria', 'Team Skull Admin', 'Alola', '#a855f7', 156, 360),
  gladion: trainerEntry('gladion', 'Gladion', 'Aether Foundation Rival', 'Alola', '#475569', 151, 360),
  lusamine: trainerEntry('lusamine', 'Lusamine', 'Aether Foundation President', 'Alola', '#eab308', 161, 360),
  nessa: trainerEntry('nessa', 'Nessa', 'Hulbury Gym Leader', 'Galar', '#0284c7', 202, 360),
  leon: trainerEntry('leon', 'Leon', 'Galar League Champion', 'Galar', '#7c3aed', 297, 360),
  iono: trainerEntry('iono', 'Iono', 'Levincia Gym Leader', 'Paldea', '#ec4899', 340, 360),
  'plasma-grunt-m': trainerEntry(
    'plasma-grunt-m',
    'Team Plasma Grunt',
    'Neo Team Plasma Operative',
    'Unova',
    '#1e293b',
    360,
    350,
  ),
  'plasma-grunt-f': trainerEntry(
    'plasma-grunt-f',
    'Team Plasma Grunt',
    'Neo Team Plasma Operative',
    'Unova',
    '#334155',
    205,
    360,
  ),
  worker: trainerEntry('worker', 'Worker', 'Industrial Complex Foreman Crew', 'Unova', '#d97706', 223, 360),
  'school-kid-m': trainerEntry('school-kid-m', 'School Kid', "Alder's Dojo Pupil", 'Unova', '#16a34a', 163, 317),
  'school-kid-f': trainerEntry('school-kid-f', 'School Kid', "Alder's Dojo Pupil", 'Unova', '#ec4899', 193, 326),
  biker: trainerEntry('biker', 'Biker', 'Route 5 Road Challenger', 'Unova', '#ea580c', 125, 360),
  beauty: trainerEntry('beauty', 'Beauty', 'Runway & Visiting Specialist', 'Unova', '#db2777', 108, 360),
  'galactic-grunt-m': trainerEntry(
    'galactic-grunt-m',
    'Team Galactic Grunt',
    'Sinnoh Multiverse Vanguard',
    'Sinnoh',
    '#4f46e5',
    173,
    360,
  ),
  'rocket-grunt-m': trainerEntry(
    'rocket-grunt-m',
    'Team Rocket Grunt',
    'Johto Syndicate Intruder',
    'Johto',
    '#9333ea',
    200,
    360,
  ),
  'aether-employee-m': trainerEntry(
    'aether-employee-m',
    'Aether Foundation Employee',
    'Aether Paradise Task Force',
    'Alola',
    '#6d28d9',
    232,
    360,
  ),
  gentleman: trainerEntry('gentleman', 'Gentleman', 'Distinguished League Veteran', 'Unova', '#92400e', 131, 360),
  'ace-trainer-m': trainerEntry(
    'ace-trainer-m',
    'Ace Trainer',
    'Elite Circuit Challenger',
    'Unova',
    '#2563eb',
    208,
    360,
  ),
  'ace-trainer-f': trainerEntry(
    'ace-trainer-f',
    'Ace Trainer',
    'Elite Circuit Challenger',
    'Unova',
    '#e11d48',
    245,
    360,
  ),
  'veteran-m': trainerEntry('veteran-m', 'Veteran', 'Master-Class Circuit Trainer', 'Unova', '#475569', 221, 360),
  'clerk-m': trainerEntry('clerk-m', 'Clerk', 'Castelia Battle Company Staff', 'Unova', '#0284c7', 100, 360),
};

const TRAINER_ART_ALIASES: Readonly<Record<string, TrainerArtSlug>> = {
  'lt. surge': 'lt-surge',
  'lt surge': 'lt-surge',
  surge: 'lt-surge',
  'crasher wake': 'crasher-wake',
  wake: 'crasher-wake',
  'shadow triad': 'shadow-triad',
  'team plasma shadow': 'shadow-triad',
  'plasma shadow': 'shadow-triad',
  shadow: 'shadow-triad',
  'kimono girl': 'kimono-girl',
  'kimono girls': 'kimono-girl',
  '5 kimono girls': 'kimono-girl',
  'team plasma grunt': 'plasma-grunt-m',
  'team plasma grunts': 'plasma-grunt-m',
  'neo team plasma grunt': 'plasma-grunt-m',
  'neo team plasma grunts': 'plasma-grunt-m',
  'plasma grunt': 'plasma-grunt-m',
  'plasma grunts': 'plasma-grunt-m',
  'team plasma grunt m': 'plasma-grunt-m',
  'team plasma male grunt': 'plasma-grunt-m',
  'plasma grunt m': 'plasma-grunt-m',
  'team plasma grunt f': 'plasma-grunt-f',
  'team plasma female grunt': 'plasma-grunt-f',
  'plasma grunt f': 'plasma-grunt-f',
  'route 20 chase': 'plasma-grunt-f',
  'school kid': 'school-kid-m',
  'school kid m': 'school-kid-m',
  'school kid seymour': 'school-kid-m',
  'school kids seymour': 'school-kid-m',
  'school kid neil': 'school-kid-m',
  seymour: 'school-kid-m',
  schoolboy: 'school-kid-m',
  'school kid f': 'school-kid-f',
  'school kid cassie': 'school-kid-f',
  'school kid alberta': 'school-kid-f',
  cassie: 'school-kid-f',
  schoolgirl: 'school-kid-f',
  'heartbreaker charles': 'biker',
  'charles the heartbreaker': 'biker',
  'motorcyclist charles': 'biker',
  charles: 'biker',
  motorcyclist: 'biker',
  roughneck: 'biker',
  'beauty charlotte': 'beauty',
  charlotte: 'beauty',
  'team galactic grunt': 'galactic-grunt-m',
  'team galactic grunts': 'galactic-grunt-m',
  'galactic grunt': 'galactic-grunt-m',
  'galactic grunts': 'galactic-grunt-m',
  'team galactic': 'galactic-grunt-m',
  'team rocket grunt': 'rocket-grunt-m',
  'team rocket grunts': 'rocket-grunt-m',
  'rocket grunt': 'rocket-grunt-m',
  'rocket grunts': 'rocket-grunt-m',
  'rocket intruder': 'rocket-grunt-m',
  'aether foundation employee': 'aether-employee-m',
  'aether foundation employees': 'aether-employee-m',
  'aether employee': 'aether-employee-m',
  'aether employee employee': 'aether-employee-m',
  'aether intercept': 'aether-employee-m',
  'ace trainer': 'ace-trainer-m',
  'ace trainer m': 'ace-trainer-m',
  'ace trainer f': 'ace-trainer-f',
  veteran: 'veteran-m',
  'veteran m': 'veteran-m',
  clerk: 'clerk-m',
  'clerk m': 'clerk-m',
  'office worker': 'clerk-m',
  'battle company': 'clerk-m',
  'professor oak': 'oak',
  'prof. oak': 'oak',
  'prof oak': 'oak',
  'professor juniper': 'juniper',
  'prof. juniper': 'juniper',
  'prof juniper': 'juniper',
  'professor sycamore': 'sycamore',
  'prof. sycamore': 'sycamore',
  'prof sycamore': 'sycamore',
  'aether president lusamine': 'lusamine',
  'mother beast lusamine': 'lusamine',
  'team flare boss lysandre': 'lysandre',
  'team flare xerosic': 'xerosic',
  'team flare admin aliana': 'aliana',
  'team flare admin bryony': 'bryony',
  'team flare admin mable': 'mable',
  'team skull boss guzma': 'guzma',
  'team skull admin plumeria': 'plumeria',
  'galactic boss cyrus': 'cyrus',
  'commander mars': 'mars',
  'commander jupiter': 'jupiter',
  'commander saturn': 'saturn',
  'galactic commander mars': 'mars',
  'galactic commander jupiter': 'jupiter',
  'galactic commander saturn': 'saturn',
  'team galactic mars': 'mars',
  'team galactic jupiter': 'jupiter',
  'team galactic saturn': 'saturn',
  'mystery man eusine': 'eusine',
  'subway boss ingo': 'ingo',
  'subway boss emmet': 'emmet',
  'executive proton': 'proton',
  'boss trainer benga': 'benga',
  'pokemon trainer az': 'az',
  'pokemon trainer dawn': 'dawn',
  'pokemon trainer lyra': 'lyra',
  'pokemon trainer calem': 'calem',
  'pokemon trainer trevor': 'trevor',
  'pokemon trainer shauna': 'shauna',
  'pokemon trainer tierno': 'tierno',
  'pokemon trainer chili': 'chili',
  'pokemon trainer cilan': 'cilan',
  'pokemon trainer cress': 'cress',
  'pokemon trainer gladion': 'gladion',
};

const TRAINER_TITLE_PREFIX_RE =
  /^(?:(?:unova|johto|kanto|hoenn|sinnoh|kalos|alola|galar|paldea|indigo\s+plateau)\s+)?(?:gym\s+leader|leader|elite\s+four|elite\s*4|e4|former\s+champion|league\s+champion|champion|team\s+plasma\s+boss|team\s+plasma\s+leader|team\s+plasma|plasma\s+boss|team\s+flare\s+boss|team\s+flare\s+admin|team\s+flare\s+scientist|team\s+flare|team\s+skull\s+boss|team\s+skull\s+admin|team\s+skull|team\s+rocket\s+boss|team\s+rocket\s+executive|team\s+rocket|galactic\s+boss|team\s+galactic\s+boss|aether\s+foundation\s+president|aether\s+president|mother\s+beast|mystery\s+man|subway\s+boss|karate\s+king|scientist|rival|living\s+legend|boss\s+trainer|pokemon\s+trainer|pkmn\s+trainer|trainer|former\s+king|king|executive|boss|sage|admin|commander|wanderer|elder|professor|prof\.?|dr\.?)\s+/;

const TRAINER_TRAILING_QUALIFIER_RE =
  /(?:(?:\s+|[-_])(?:#?\d+|r\d+|v\d+|rematch|battle\s*\d+|round\s*\d+|normal|challenge|easy|mode|castle|seasons|sinjoh|pupils))+$/;

const TRAINER_POSSESSIVE_TAIL_RE = /['\u2019]s\b.*$/;

function hasTrainerPortrait(slug: string): slug is TrainerArtSlug {
  return Object.hasOwn(TRAINER_PORTRAIT_ART, slug);
}

function lookupTrainerDirect(candidate: string): TrainerArtSlug | null {
  if (!candidate) {
    return null;
  }
  if (hasTrainerPortrait(candidate)) {
    return candidate;
  }
  if (Object.hasOwn(TRAINER_ART_ALIASES, candidate)) {
    return TRAINER_ART_ALIASES[candidate] ?? null;
  }
  const hyphenated = candidate.replaceAll(/\s+/g, '-');
  if (hasTrainerPortrait(hyphenated)) {
    return hyphenated;
  }
  if (candidate.startsWith('kimono girl') && hasTrainerPortrait('kimono-girl')) {
    return 'kimono-girl';
  }
  if (candidate.startsWith('worker ') && hasTrainerPortrait('worker')) {
    return 'worker';
  }
  if (candidate.startsWith('school kid ') && hasTrainerPortrait('school-kid-m')) {
    return /\b(?:cassie|alberta|female|f)\b|\u2640/.test(candidate) ? 'school-kid-f' : 'school-kid-m';
  }
  if (
    (candidate.startsWith('biker ') || candidate.startsWith('motorcyclist ') || candidate.startsWith('roughneck ')) &&
    hasTrainerPortrait('biker')
  ) {
    return 'biker';
  }
  if (candidate.startsWith('beauty ') && hasTrainerPortrait('beauty')) {
    return 'beauty';
  }
  if (
    (candidate.startsWith('team plasma grunt') ||
      candidate.startsWith('neo team plasma grunt') ||
      candidate.startsWith('plasma grunt')) &&
    hasTrainerPortrait('plasma-grunt-m')
  ) {
    return /\b(?:female|f)\b|\u2640/.test(candidate) ? 'plasma-grunt-f' : 'plasma-grunt-m';
  }
  if (
    (candidate.startsWith('team galactic grunt') || candidate.startsWith('galactic grunt')) &&
    hasTrainerPortrait('galactic-grunt-m')
  ) {
    return 'galactic-grunt-m';
  }
  if (
    (candidate.startsWith('team rocket grunt') || candidate.startsWith('rocket grunt')) &&
    hasTrainerPortrait('rocket-grunt-m')
  ) {
    return 'rocket-grunt-m';
  }
  if (
    (candidate.startsWith('aether employee') || candidate.startsWith('aether foundation employee')) &&
    hasTrainerPortrait('aether-employee-m')
  ) {
    return 'aether-employee-m';
  }
  if (candidate.startsWith('gentleman ') && hasTrainerPortrait('gentleman')) {
    return 'gentleman';
  }
  if (candidate.startsWith('ace trainer ') && hasTrainerPortrait('ace-trainer-m')) {
    return /\b(?:female|f)\b|\u2640/.test(candidate) ? 'ace-trainer-f' : 'ace-trainer-m';
  }
  if (candidate.startsWith('veteran ') && hasTrainerPortrait('veteran-m')) {
    return 'veteran-m';
  }
  if ((candidate.startsWith('clerk ') || candidate.startsWith('office worker ')) && hasTrainerPortrait('clerk-m')) {
    return 'clerk-m';
  }
  return null;
}

function normalizeSingleTrainerCandidate(rawSegment: string): TrainerArtSlug | null {
  let candidate = rawSegment
    .replaceAll(/\([^)]*\)/g, ' ')
    .replace(TRAINER_POSSESSIVE_TAIL_RE, '')
    .replaceAll(/[_/]+/g, ' ')
    .replaceAll(/\s+/g, ' ')
    .trim();

  if (!candidate) {
    return null;
  }

  const initial = lookupTrainerDirect(candidate);
  if (initial) {
    return initial;
  }

  // Collapse duplicated single-token names such as "wattson wattson" or "brycen brycen".
  const dupMatch = /^([a-z0-9-]+)\s+\1$/.exec(candidate);
  if (dupMatch?.[1]) {
    const deduped = lookupTrainerDirect(dupMatch[1]);
    if (deduped) {
      return deduped;
    }
  }

  let prev = '';
  while (candidate && candidate !== prev) {
    prev = candidate;
    candidate = candidate.replace(TRAINER_TITLE_PREFIX_RE, '').trim();
    candidate = candidate.replace(TRAINER_TRAILING_QUALIFIER_RE, '').trim();
    const hit = lookupTrainerDirect(candidate);
    if (hit) {
      return hit;
    }
    const innerDup = /^([a-z0-9-]+)\s+\1$/.exec(candidate);
    if (innerDup?.[1]) {
      const deduped = lookupTrainerDirect(innerDup[1]);
      if (deduped) {
        return deduped;
      }
    }
  }

  // Fallback for hyphenated keys such as "hugh-2", "colress-1", "silver-3".
  const hyphenHead = candidate.split('-')[0]?.trim() || '';
  if (hyphenHead && hasTrainerPortrait(hyphenHead)) {
    return hyphenHead;
  }

  return null;
}

export function resolveTrainerArtSlugs(bossSlugOrName: string): ReadonlyArray<TrainerArtSlug> {
  if (!bossSlugOrName) {
    return [];
  }

  let normalized = bossSlugOrName
    .replaceAll(/&amp;/gi, '&')
    .replaceAll(/&nbsp;/gi, ' ')
    .replaceAll(/&#x27;|&#39;|&apos;|&rsquo;/gi, "'")
    .normalize('NFKD')
    .replaceAll(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase();

  if (!normalized) {
    return [];
  }

  normalized = normalized
    .replace(/^#/, '')
    .replace(/^boss[-_:]/, '')
    .trim();

  const exact = lookupTrainerDirect(normalized);
  if (exact) {
    return [exact];
  }

  // Strip subtitle dividers ("Hugh · Floccesy Ranch", "Cheren - Aspertia Gym").
  const primarySegment = normalized.split(/\s*(?:·|\u2014|\u2013|\||:(?!\/\/)|\s-\s)\s*/)[0]?.trim();
  if (!primarySegment) {
    return [];
  }

  const direct = normalizeSingleTrainerCandidate(primarySegment);
  if (direct) {
    return [direct];
  }

  // Split compound battle names ("Ghetsis & Hugh #5", "Hilda & Hilbert", "Cheren + Bianca").
  const parts = primarySegment.split(/\s*(?:&|\+|\band\b|\/)\s*/).filter(Boolean);
  const resolved: Array<TrainerArtSlug> = [];
  for (const part of parts) {
    const slug = normalizeSingleTrainerCandidate(part);
    if (slug && !resolved.includes(slug)) {
      resolved.push(slug);
    }
  }
  return resolved;
}

const TRAINER_SPRITE_ID_ART: Readonly<Record<string, TrainerArtSlug>> = {
  '4': 'school-kid-m',
  '5': 'school-kid-f',
  '26': 'worker',
  '65': 'clerk-m',
  '149': 'plasma-grunt-m',
  '150': 'plasma-grunt-f',
  '189': 'aether-employee-m',
  '190': 'aether-employee-m',
  '210': 'galactic-grunt-m',
  '219': 'beauty',
  '250': 'rocket-grunt-m',
  '258': 'kimono-girl',
};

export function resolveTrainerArtSlugFromSpriteId(trSpr: string): TrainerArtSlug | null {
  const key = trSpr.trim();
  if (!key || !Object.hasOwn(TRAINER_SPRITE_ID_ART, key)) {
    return null;
  }
  const slug = TRAINER_SPRITE_ID_ART[key];
  return slug && hasTrainerPortrait(slug) ? slug : null;
}

export function resolveTrainerArtSlug(bossSlugOrName: string): string | null {
  return resolveTrainerArtSlugs(bossSlugOrName)[0] ?? null;
}
