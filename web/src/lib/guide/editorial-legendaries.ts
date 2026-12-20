import { TCOL, TYPE_EFF, TYPES, esc } from '../assets';
import { isElement } from '../dom-guards';
import {
  DEX_EDITORIAL_ART,
  EDITORIAL_ART_CATALOG,
  getEditorialArtUrl,
  getEditorialArtWrapPolygon,
} from '../editorial-art';
import type { EditorialArtEntry, EditorialArtSlug } from '../editorial-art';

interface LegendaryDossier {
  readonly bleed: string;
  readonly epithet: string;
  readonly pill: string;
  readonly catchRate: number;
  readonly story: string;
  readonly tacticalTip: string;
}

const LEGENDARY_DOSSIERS: Readonly<Partial<Record<EditorialArtSlug, LegendaryDossier>>> = {
  'kyurem-black': {
    bleed: 'KYUREM',
    epithet: 'THE BOUNDARY POKÉMON · DNA SPLICERS FUSION',
    pill: 'UNBREAKABLE BOSS · POSTGAME',
    catchRate: 3,
    story:
      'Deep beneath Giant Chasm, Ghetsis forces Zekrom into Kyurem’s frozen shell. With 170 Base Attack and Teravolt bypassing Levitate, Sturdy, and Solid Rock, Freeze Shock and Fusion Bolt delete unprepared leads on contact.',
    tacticalTip:
      'Pivot Protect on Freeze Shock’s charge turn, chip with Fighting or Steel STAB, and save your Dusk or Timer Balls for the postgame capture.',
  },
  'kyurem-white': {
    bleed: 'KYUREM',
    epithet: 'THE BOUNDARY POKÉMON · DNA SPLICERS FUSION',
    pill: 'DNA FUSION · POSTGAME',
    catchRate: 3,
    story:
      'Fusing Reshiram with Kyurem unleashes 170 Base Special Attack backed by Turboblaze, burning clean through Flash Fire, Sturdy, and Thick Fat checks across the entire roster.',
    tacticalTip:
      'Bring a dedicated special wall with Rock or Fighting coverage and pack Timer Balls for extended cavern capture turns.',
  },
  kyurem: {
    bleed: 'KYUREM',
    epithet: 'THE BOUNDARY POKÉMON · GIANT CHASM CRATER',
    pill: 'STORY CLIMAX · STATIC LEGEND',
    catchRate: 3,
    story:
      'Waiting at the frozen heart of Giant Chasm, Kyurem wields balanced 130 offensive stats and Glaciate speed control before unlocking its DNA Splicers fusions with Reshiram or Zekrom.',
    tacticalTip:
      'Lead with False Swipe and Thunder Wave or Spore, watch out for Scary Face and Glaciate speed drops, and throw Dusk Balls inside the cavern.',
  },
  reshiram: {
    bleed: 'RESHIRAM',
    epithet: 'THE VAST WHITE POKÉMON · DRAGONSPIRAL TOWER',
    pill: 'TAO TRIO · STATIC LEGEND',
    catchRate: 3,
    story:
      'Awakened from the Light Stone, Reshiram pairs 150 Base Special Attack with Turboblaze and unresisted Dragon / Fire dual STAB.',
    tacticalTip:
      'Anchor against Fusion Flare with a bulky Water or Dragon pivot, then stall turns with Dusk or Ultra Balls after statusing.',
  },
  zekrom: {
    bleed: 'ZEKROM',
    epithet: 'THE DEEP BLACK POKÉMON · DRAGONSPIRAL TOWER',
    pill: 'TAO TRIO · STATIC LEGEND',
    catchRate: 3,
    story:
      'Born from the Dark Stone, Zekrom hammers physical walls with 150 Base Attack, Teravolt, and devastating Dragon / Electric coverage.',
    tacticalTip:
      'Bring a Ground type to absorb Fusion Bolt safely while setting up status and False Swipe for a clean capture.',
  },
  cobalion: {
    bleed: 'COBALION',
    epithet: 'THE IRON WILL POKÉMON · SWORDS OF JUSTICE',
    pill: 'UNOVA STATIC · ROUTE 13',
    catchRate: 3,
    story:
      'The steel-armored leader of the Swords of Justice tests your squad on Route 13 with 129 Base Defense, 108 Speed, and Sacred Sword ignoring defensive boosts.',
    tacticalTip:
      'Avoid Dark moves that trigger Justified Attack boosts; use Ground or Fire chip and paralyze before throwing Ultra or Timer Balls.',
  },
  terrakion: {
    bleed: 'TERRAKION',
    epithet: 'THE CAVERN POKÉMON · SWORDS OF JUSTICE',
    pill: 'UNOVA STATIC · ROUTE 22',
    catchRate: 3,
    story:
      'Guarding the rocky ledges of Route 22, Terrakion pairs 129 Base Attack and 108 Speed with one of the deadliest Rock / Fighting offensive profiles in Unova.',
    tacticalTip:
      'Lead with an Intimidate pivot or Ghost immunity to Sacred Sword, paralyze immediately, and avoid Dark attacks that activate Justified.',
  },
  virizion: {
    bleed: 'VIRIZION',
    epithet: 'THE GRASSLAND POKÉMON · SWORDS OF JUSTICE',
    pill: 'UNOVA STATIC · ROUTE 11',
    catchRate: 3,
    story:
      'Standing sentinel on Route 11, Virizion boasts 129 Base Special Defense and 108 Speed, shrugging off Water and Electric hits while punishing slow walls.',
    tacticalTip:
      'Physical Flying or Poison pivots control the fight cleanly; keep status active and watch for Giga Drain recovery.',
  },
  keldeo: {
    bleed: 'KELDEO',
    epithet: 'THE COLT POKÉMON · SWORDS OF JUSTICE',
    pill: 'MYTHICAL · PLEDGE GROVE',
    catchRate: 3,
    story:
      'Trained by the Swords of Justice, Keldeo surges to 129 Base Special Attack and 108 Speed with Secret Sword striking physical Defense.',
    tacticalTip:
      'Bring a Psychic or Grass check that resists Water and Fighting, and visit Pledge Grove to unlock its Resolute Form.',
  },
  meloetta: {
    bleed: 'MELOETTA',
    epithet: 'THE MELODY POKÉMON · RELIC SONG FORM SHIFT',
    pill: 'MYTHICAL ENCOUNTER',
    catchRate: 3,
    story:
      'Capable of shifting between Aria and Pirouette forms via Relic Song, Meloetta blends 128 Special Attack and Special Defense with deceptive physical speed.',
    tacticalTip:
      'Pack status protection against Sing and Psychic drops, then catch reliably once False Swipe and paralysis are locked in.',
  },
  genesect: {
    bleed: 'GENESECT',
    epithet: 'THE PALEOZOIC POKÉMON · TEAM PLASMA APEX',
    pill: 'MYTHICAL · DOWNLOAD',
    catchRate: 3,
    story:
      'Revived and armored by Team Plasma, Genesect brings Download boosts, 120 mixed offenses, and Techno Blast coverage with only a single Fire weakness.',
    tacticalTip:
      'Check whether Download boosts Attack or Special Attack on turn one, and keep a Fire-resisting False Swiper healthy while stalling.',
  },
  'ho-oh': {
    bleed: 'HO-OH',
    epithet: 'THE RAINBOW POKÉMON · BELL TOWER SUMMIT',
    pill: 'JOHTO TOWER CLIMAX',
    catchRate: 3,
    story:
      'Perched atop Bell Tower, Ho-Oh commands 154 Base Special Defense, Sacred Fire burns, and Regenerator recovery across prolonged battles.',
    tacticalTip:
      'Bring a Flash Fire or Rock-resisting status lead, track Sacred Fire PP carefully, and rely on Timer Balls after turn 10.',
  },
  lugia: {
    bleed: 'LUGIA',
    epithet: 'THE DIVING POKÉMON · WHIRL ISLANDS DEPTHS',
    pill: 'JOHTO DEPTHS CLIMAX',
    catchRate: 3,
    story:
      'Resting beneath the Whirl Islands waterfall, Lugia pairs 154 Base Special Defense, 130 Defense, and Multiscale to shrug off opening hits.',
    tacticalTip:
      'Break Multiscale on turn one, apply paralysis or sleep, and capitalize on Dusk Ball bonuses inside the subterranean cavern.',
  },
  mewtwo: {
    bleed: 'MEWTWO',
    epithet: 'THE GENETIC POKÉMON · APEX PSYCHIC',
    pill: 'APEX LEGENDARY · STATIC',
    catchRate: 3,
    story:
      'Engineered for peak combat, Mewtwo threatens instant sweeps with 154 Base Special Attack, 130 Speed, and Psystrike hitting physical Defense.',
    tacticalTip:
      'Anchor with a bulky Dark type immune to Psystrike, clear Recover pressure with Taunt or Sleep, and bring Dusk or Timer Balls.',
  },
  rayquaza: {
    bleed: 'RAYQUAZA',
    epithet: 'THE SKY HIGH POKÉMON · AIR LOCK APEX',
    pill: 'APEX LEGENDARY · STATIC',
    catchRate: 3,
    story:
      'Ruling the upper stratosphere with 150 Base Attack and Special Attack, Rayquaza cancels all weather effects with Air Lock and snowballs rapidly.',
    tacticalTip:
      'Neutralize Outrage or Dragon Dance setup with a Steel or Fairy pivot, keep it asleep, and lean on Timer Balls once chipped.',
  },
  suicune: {
    bleed: 'SUICUNE',
    epithet: 'THE AURORA POKÉMON · LEGENDARY BEAST',
    pill: 'JOHTO LEGENDARY · STATIC',
    catchRate: 3,
    story:
      'Embodying the north wind with 115 Defense and 115 Special Defense, Suicune turns into a fortress if allowed to stack Calm Mind boosts.',
    tacticalTip:
      'Bring a Water Absorb or Storm Drain check plus Taunt or Haze so Calm Mind never snowballs during capture attempts.',
  },
  victini: {
    bleed: 'VICTINI',
    epithet: 'THE VICTORY POKÉMON · LIBERTY GARDEN',
    pill: 'MYTHICAL · VICTORY STAR',
    catchRate: 3,
    story:
      'Blazing with 100 across every base stat and Victory Star boosting team accuracy, Victini hits far above its weight class with V-create and Searing Shot.',
    tacticalTip: 'Lead with a Flash Fire or bulky Water check to soak Fire STAB safely, then status and chip cleanly.',
  },
  volcarona: {
    bleed: 'VOLCARONA',
    epithet: 'THE SUN POKÉMON · RELIC CASTLE SANCTUM',
    pill: 'ANCIENT STATIC · RELIC CASTLE',
    catchRate: 15,
    story:
      'Guarding the lowest chamber of Relic Castle, Volcarona brings 135 Base Special Attack and Quiver Dance far earlier than normal evolution allows.',
    tacticalTip:
      'Use a Rock-resistant Water or Fire-immune pivot, stop Quiver Dance setup early, and take advantage of Dusk Balls underground.',
  },
};

const TYPE_INDEX_BY_NAME: Readonly<Record<string, number>> = Object.fromEntries(
  TYPES.map((name, idx) => [name.toLowerCase(), idx]),
);

const CATALOG_BY_NAME: ReadonlyMap<string, EditorialArtEntry> = new Map(
  Object.values(EDITORIAL_ART_CATALOG).map((item) => [item.name.toLowerCase(), item]),
);

function lookupCatalogSlug(slug: string): EditorialArtEntry | undefined {
  if (!slug || !Object.hasOwn(EDITORIAL_ART_CATALOG, slug)) {
    return undefined;
  }
  return EDITORIAL_ART_CATALOG[slug as EditorialArtSlug];
}

function resolveLegendaryArt(
  dexNum: number,
  spriteKey: string,
  titleText: string,
  nationalDexNum = Number.NaN,
): EditorialArtEntry | undefined {
  if (spriteKey === '646_f2' || /kyurem[-\s]*black|black\s+kyurem/i.test(titleText)) {
    return EDITORIAL_ART_CATALOG['kyurem-black'];
  }
  if (spriteKey === '646_f1' || /kyurem[-\s]*white|white\s+kyurem/i.test(titleText)) {
    return EDITORIAL_ART_CATALOG['kyurem-white'];
  }
  const cleanTitle = titleText.replaceAll('\u00a0', ' ').replaceAll(/\s+/g, ' ').trim();
  if (/galarian\s+([a-z]+)/i.test(cleanTitle)) {
    const m = /galarian\s+([a-z]+)/i.exec(cleanTitle);
    const hit = m?.[1] ? lookupCatalogSlug(`${m[1].toLowerCase()}-galar`) : undefined;
    if (hit) {
      return hit;
    }
  }
  if (/origin\s+forme?/i.test(cleanTitle) && /giratina/i.test(cleanTitle)) {
    const hit = lookupCatalogSlug('giratina-origin');
    if (hit) {
      return hit;
    }
  }
  if (/eternal/i.test(cleanTitle) && /floette/i.test(cleanTitle)) {
    const hit = lookupCatalogSlug('floette-eternal');
    if (hit) {
      return hit;
    }
  }

  const lowerFull = cleanTitle.toLowerCase();
  const byFullName = CATALOG_BY_NAME.get(lowerFull);
  if (byFullName) {
    return byFullName;
  }

  const baseTitle = cleanTitle.replaceAll(/\s*\([^)]*\)\s*/g, ' ').trim();
  const slugDirect = baseTitle
    .replaceAll(/([a-z])([A-Z])/g, '$1-$2')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '-')
    .replaceAll(/^-|-$/g, '');
  const bySlug = lookupCatalogSlug(slugDirect);
  if (bySlug) {
    return bySlug;
  }

  const byBaseName = CATALOG_BY_NAME.get(baseTitle.toLowerCase());
  if (byBaseName) {
    return byBaseName;
  }

  if (Number.isFinite(dexNum) && dexNum > 0 && DEX_EDITORIAL_ART[dexNum]) {
    return DEX_EDITORIAL_ART[dexNum];
  }

  if (Number.isFinite(nationalDexNum) && nationalDexNum > 0 && DEX_EDITORIAL_ART[nationalDexNum]) {
    return DEX_EDITORIAL_ART[nationalDexNum];
  }

  const words = baseTitle.split(/\s+/).filter(Boolean);
  for (const word of words) {
    const byWord = lookupCatalogSlug(word.toLowerCase().replaceAll(/[^a-z0-9]+/g, ''));
    if (byWord) {
      return byWord;
    }
  }
  return undefined;
}

function parseTypesFromIcons(container: ParentNode): Array<number> {
  const found: Array<number> = [];
  container.querySelectorAll<HTMLElement>('.t-img, .t-img-sm, .t-img-xs').forEach((icon) => {
    const label = (icon.getAttribute('aria-label') || icon.getAttribute('title') || '').trim().toLowerCase();
    const ti = TYPE_INDEX_BY_NAME[label];
    if (ti !== undefined && !found.includes(ti)) {
      found.push(ti);
    }
  });
  return found;
}

function computeWeaknessTelemetry(typeIds: ReadonlyArray<number>): { countLabel: string; detailLabel: string } {
  if (typeIds.length === 0) {
    return { countLabel: 'SCOUT', detailLabel: 'CHECK MATCHUPS' };
  }
  const weakList: Array<{ name: string; mult: number }> = [];
  for (let atk = 0; atk < TYPES.length; atk++) {
    const row = TYPE_EFF[atk];
    if (!row) {
      continue;
    }
    let mult = 1;
    for (const def of typeIds) {
      mult *= row[def] ?? 1;
    }
    if (mult >= 2) {
      const tName = TYPES[atk];
      if (tName) {
        weakList.push({ name: tName.toUpperCase(), mult });
      }
    }
  }
  weakList.sort((a, b) => b.mult - a.mult);
  if (weakList.length === 0) {
    return { countLabel: '0× <span>WEAK</span>', detailLabel: 'NO WEAKNESSES' };
  }
  const topThree = weakList
    .slice(0, 3)
    .map((w) => (w.mult >= 4 ? `${w.name} 4×` : w.name))
    .join(' · ');
  return {
    countLabel: `${weakList.length}× <span>WEAK</span>`,
    detailLabel: topThree,
  };
}

function parsePeakStat(statPairs: ReadonlyArray<readonly [label: string, val: number]>): {
  bigHtml: string;
  label: string;
} {
  let bestVal = 0;
  const bestLabels: Array<string> = [];
  for (const [label, val] of statPairs) {
    if (!Number.isFinite(val) || val <= 0) {
      continue;
    }
    if (val > bestVal) {
      bestVal = val;
      bestLabels.length = 0;
      bestLabels.push(label.toUpperCase());
    } else if (val === bestVal && bestLabels.length < 2) {
      bestLabels.push(label.toUpperCase());
    }
  }
  if (bestVal <= 0) {
    return { bigHtml: '<em>APEX</em>', label: 'PEAK BASE STAT' };
  }
  return {
    bigHtml: `${bestVal} <span>${esc(bestLabels.join('/'))}</span>`,
    label: 'PEAK BASE STAT',
  };
}

function parseUnlockTelemetry(
  rawUnlock: string,
  staticKind: string,
  fallbackSub: string,
): { readonly bigHtml: string; readonly sub: string } {
  const clean = rawUnlock.replaceAll(/\s+/g, ' ').trim();
  const fallback = (fallbackSub || 'ONE-TIME ENCOUNTER').toUpperCase();

  const badgesMatch = /^Requires:\s*(\d+)\s+badges?(?:\s*[·\u2014:-]\s*(.*))?$/i.exec(clean);
  if (badgesMatch?.[1]) {
    const count = Number.parseInt(badgesMatch[1], 10);
    const label = count === 1 ? 'BADGE' : 'BADGES';
    const detail = badgesMatch[2]?.trim();
    return {
      bigHtml: `<em>${count}</em> ${label}`,
      sub: (detail || fallback).toUpperCase(),
    };
  }

  const champMatch = /^Requires:\s*Champion(?:\s*[·\u2014:-]\s*(.*))?$/i.exec(clean);
  if (champMatch) {
    const detail = champMatch[1]?.trim();
    return {
      bigHtml: '<em>POSTGAME</em>',
      sub: (detail || 'AFTER HALL OF FAME').toUpperCase(),
    };
  }

  const respawnMatch = /^Postgame\s+respawn\b\s*(.*)$/i.exec(clean);
  if (respawnMatch) {
    const detail = respawnMatch[1]?.replace(/^[·\u2014:-]\s*/, '').trim();
    return {
      bigHtml: '<em>RESPAWN</em>',
      sub: (detail || 'AFTER HALL OF FAME').toUpperCase(),
    };
  }

  const postgameMatch = /^Postgame\b(?:\s*[·\u2014:-]\s*(.*))?$/i.exec(clean);
  if (postgameMatch) {
    const detail = postgameMatch[1]?.trim();
    return {
      bigHtml: '<em>POSTGAME</em>',
      sub: (detail || 'AFTER HALL OF FAME').toUpperCase(),
    };
  }

  const evolveMatch = /^Evolve\s+(.+)$/i.exec(clean);
  if (evolveMatch?.[1]) {
    return {
      bigHtml: '<em>EVOLVE</em>',
      sub: evolveMatch[1].trim().toUpperCase(),
    };
  }

  const breedMatch = /^Breed\s+(.+)$/i.exec(clean);
  if (breedMatch?.[1]) {
    return {
      bigHtml: '<em>BREED</em>',
      sub: breedMatch[1].trim().toUpperCase(),
    };
  }

  const wildMatch = /^Wild\b.*?\((\d+%)[^)]*\)/i.exec(clean);
  if (wildMatch?.[1]) {
    return {
      bigHtml: `WILD <em>${esc(wildMatch[1])}</em>`,
      sub: clean.toUpperCase(),
    };
  }

  const starterMatch = /^Starter\s+Pok[eé]mon\s*(.*)$/i.exec(clean);
  if (starterMatch) {
    const detail = starterMatch[1]?.trim();
    return {
      bigHtml: '<em>STARTER</em>',
      sub: (detail || clean).toUpperCase(),
    };
  }

  const giftMatch = /^Gift\b\s*(.*)$/i.exec(clean);
  if (giftMatch) {
    const detail = giftMatch[1]?.replace(/^[·\u2014:-]\s*/, '').trim();
    return {
      bigHtml: '<em>GIFT</em>',
      sub: (detail || fallback).toUpperCase(),
    };
  }

  if (staticKind === 'gift') {
    return {
      bigHtml: '<em>GIFT</em>',
      sub: (clean || fallback).toUpperCase(),
    };
  }

  const ordBadgeMatch = /\b(\d+)(?:st|nd|rd|th)?\s+badge\b/i.exec(clean);
  if (ordBadgeMatch?.[1]) {
    const count = Number.parseInt(ordBadgeMatch[1], 10);
    return {
      bigHtml: `<em>${count}</em> ${count === 1 ? 'BADGE' : 'BADGES'}`,
      sub: clean.toUpperCase(),
    };
  }

  if (/^(?:sail|via|after|once|show|beat|defeat|talk|inspect)\b/i.test(clean)) {
    return {
      bigHtml: '<em>UNLOCK</em>',
      sub: clean.toUpperCase(),
    };
  }

  return {
    bigHtml: '<em>STATIC</em>',
    sub: (clean || fallback).toUpperCase(),
  };
}

function buildTelemetryLedgerHtml(params: {
  readonly levelText: string;
  readonly levelSub: string;
  readonly statBigHtml: string;
  readonly statSub: string;
  readonly weakBigHtml: string;
  readonly weakSub: string;
  readonly unlockBigHtml: string;
  readonly unlockSub: string;
}): string {
  return (
    '<div class="v2-tele-ledger">' +
    `<div class="v2-tele-cell"><div class="v2-tele-big">${params.levelText}</div><div class="v2-tele-k v2-mono">${esc(params.levelSub)}</div></div>` +
    `<div class="v2-tele-cell"><div class="v2-tele-big">${params.statBigHtml}</div><div class="v2-tele-k v2-mono">${esc(params.statSub)}</div></div>` +
    `<div class="v2-tele-cell"><div class="v2-tele-big">${params.weakBigHtml}</div><div class="v2-tele-k v2-mono">${esc(params.weakSub)}</div></div>` +
    `<div class="v2-tele-cell"><div class="v2-tele-big">${params.unlockBigHtml}</div><div class="v2-tele-k v2-mono">${esc(params.unlockSub)}</div></div>` +
    '</div>'
  );
}

function extractCleanSpeciesName(raw: string): string {
  return raw
    .replace(/^#\d+\s*/, '')
    .replaceAll(/\bLv\s*\d+\b/gi, '')
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function classifyLegendStatColor(val: number): string {
  if (val < 60) {
    return '#e11d48';
  }
  if (val < 90) {
    return '#d97706';
  }
  if (val < 115) {
    return '#10b981';
  }
  return 'var(--primary, #fbbf24)';
}

function upgradeLegendActionPill(lbl: HTMLLabelElement): void {
  const cb = lbl.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
  if (!cb) {
    return;
  }
  lbl.classList.remove('trk-cb-only', 'trk-pill-sm');
  lbl.classList.add('trk-action-pill');
  lbl.dataset['trkVerbIdle'] = 'Obtained';
  lbl.dataset['trkVerbDone'] = 'Obtained';
  const isDone = cb.checked;
  lbl.classList.toggle('trk-done', isDone);
  const existingTxt = lbl.querySelector<HTMLElement>('.trk-pill-txt');
  if (existingTxt) {
    existingTxt.dataset['trkIdle'] = 'Obtained';
    existingTxt.dataset['trkDone'] = 'Obtained';
    existingTxt.textContent = 'Obtained';
  } else {
    const span = lbl.ownerDocument.createElement('span');
    span.className = 'trk-pill-txt';
    span.dataset['trkIdle'] = 'Obtained';
    span.dataset['trkDone'] = 'Obtained';
    span.textContent = 'Obtained';
    lbl.append(span);
  }
  lbl.setAttribute('aria-label', isDone ? 'Obtained: click to unmark' : 'Obtained');
}

function upgradeLegendaryDirectoryCard(card: HTMLElement): void {
  if (card.dataset['edV2Legend'] === '1') {
    return;
  }
  card.dataset['edV2Legend'] = '1';

  const doc = card.ownerDocument;
  const dexNum = Number.parseInt(card.dataset['dex'] || '', 10);
  const dexNumDisplay =
    card.querySelector('.dex-num')?.textContent?.trim() || (Number.isFinite(dexNum) ? `#${dexNum}` : '');
  const nationalDexNum = Number.parseInt(dexNumDisplay.replaceAll(/\D+/g, ''), 10);
  const sprImg = card.querySelector<HTMLImageElement>('img.dex-spr');
  const spriteKey = sprImg?.dataset['mon'] || '';
  const modeBadge = card.querySelector<HTMLElement>('.leg-mode-badge');
  const nmClone = card.querySelector('.dex-nm')?.cloneNode(true) as HTMLElement | null;
  nmClone?.querySelectorAll('.dex-num, .gp-lv-pill, .leg-mode-badge').forEach((n) => n.remove());
  const speciesName =
    extractCleanSpeciesName(nmClone?.textContent || card.querySelector('.dex-nm')?.textContent || '') || 'Legendary';

  const art = resolveLegendaryArt(dexNum, spriteKey, speciesName, nationalDexNum);
  const dossier = art ? LEGENDARY_DOSSIERS[art.slug] : undefined;

  const lvNum =
    card.dataset['staticLv'] || card.querySelector('.gp-lv-pill')?.textContent?.replaceAll(/\D+/g, '') || '';
  const staticZone = (card.dataset['staticZone'] || '').trim() || 'SPECIAL ENCOUNTER';
  const staticCat = (card.dataset['staticCat'] || '').trim() || 'STATIC ENCOUNTER';
  const staticKind = (card.dataset['staticKind'] || 'static').trim();
  const trkLbl = card.querySelector<HTMLLabelElement>('label.trk-pill-lbl');
  const typesEl = card.querySelector<HTMLElement>('.dex-card-types');
  const absEl = card.querySelector<HTMLElement>('.dex-abs');
  const unlockRaw = card.querySelector('.dex-desc-snip')?.textContent?.trim() || '';
  const ctaLabel =
    (card.querySelector('.dex-card-cta')?.textContent || 'Encounter moves')
      .replaceAll(/[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu, '')
      .trim() || 'Encounter moves';

  const typeIds = parseTypesFromIcons(card);
  const primaryTypeColor = typeIds[0] !== undefined ? TCOL[typeIds[0]] : undefined;
  if (primaryTypeColor) {
    card.style.setProperty('--leg-accent', primaryTypeColor);
  }

  const statPairs: Array<readonly [string, number]> = [];
  card.querySelectorAll('.dex-mini-stats .dex-ms').forEach((cell) => {
    const k = cell.querySelector('span')?.textContent?.trim() || '';
    const v = Number.parseInt(cell.querySelector('b')?.textContent?.trim() || '', 10);
    if (k && Number.isFinite(v)) {
      statPairs.push([k, v]);
    }
  });
  const bst = statPairs.reduce((sum, [, val]) => sum + val, 0);
  const peak = parsePeakStat(statPairs);
  const primaryAbility = absEl?.querySelector('b')?.textContent?.trim().toUpperCase() || peak.label;
  const weak = computeWeaknessTelemetry(typeIds);
  const unlockTele = parseUnlockTelemetry(unlockRaw, staticKind, staticCat);

  const bleedText =
    dossier?.bleed ??
    art?.name.split(/[\s(]+/)[0]?.toUpperCase() ??
    speciesName.split(/[\s(]+/)[0]?.toUpperCase() ??
    'LEGEND';

  const storyText =
    dossier?.story ??
    (staticKind === 'gift'
      ? `Special gift Pokémon obtained at ${staticZone}. ${unlockRaw || 'Claimable once per save file.'}`
      : `Special static encounter with ${speciesName} at ${staticZone}. ${unlockRaw || 'Prepare status infliction, False Swipe, and Dusk or Timer Balls before engaging.'}`);
  const tipText =
    dossier?.tacticalTip ??
    (staticKind === 'gift'
      ? 'Check your party slots before claiming and inspect the full Pokédex entry to plan its nature, held item, and coverage moves.'
      : 'Save directly in front of the encounter, inflict paralysis or sleep on turn one, and keep your team healthy while stalling for capture.');

  card.classList.add('gift-page', 'is-static', 'ed-specimen-plate', 'v2-leg-host', 'is-unified');
  if (art) {
    card.classList.add('v2-leg-featured', 'has-v2-art');
  }

  // 1. Topbar (.gp-topbar)
  const topbar = doc.createElement('div');
  topbar.className = 'gp-topbar';
  const kicker = doc.createElement('div');
  kicker.className = 'gp-kicker inline-flex items-center gap-1.5 min-w-0';
  const topParts = [staticCat.toUpperCase(), staticZone.toUpperCase()].filter(Boolean);
  kicker.innerHTML =
    '<span class="icon-[lucide--star] size-3.5 shrink-0 opacity-80" aria-hidden="true"></span>' +
    `<span class="truncate">${esc(topParts.join(' · '))}</span>`;
  if (modeBadge) {
    kicker.append(modeBadge);
  }
  topbar.append(kicker);

  const topActions = doc.createElement('div');
  topActions.className = 'inline-flex items-center gap-2.5 shrink-0';
  const ctaEl = doc.createElement('span');
  ctaEl.className =
    'dex-card-cta inline-flex items-center gap-0.5 font-mono text-[10px] font-bold uppercase tracking-[0.06em] text-milestone-fg shrink-0';
  ctaEl.innerHTML = `<span>${esc(ctaLabel)}</span><span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span>`;
  topActions.append(ctaEl);
  if (trkLbl) {
    upgradeLegendActionPill(trkLbl);
    topActions.append(trkLbl);
  }
  topbar.append(topActions);

  // 2. Unified Full-Width Legendary Plate (Header w/ Lv/BST/Types/Ability + Description | Base Stats | Artwork)
  const plate = doc.createElement('div');
  plate.className = 'v2-leg-plate ed-grain v2-leg-spread is-unified';
  if (primaryTypeColor) {
    plate.style.setProperty('--leg-accent', primaryTypeColor);
  }
  const artHtml = art
    ? `<img class="v2-leg-art is-staged" src="${esc(getEditorialArtUrl(art.slug))}" alt="${esc(art.alt)}" width="212" height="212" loading="lazy" decoding="async" onerror="this.hidden=true">`
    : '';
  const pillLabel = dossier?.pill ?? `${staticCat.toUpperCase()}${dexNumDisplay ? ` · ${dexNumDisplay}` : ''}`;

  const statsCardHtml =
    statPairs.length > 0
      ? '<div class="v2-leg-stats-card">' +
        '<div class="v2-leg-stats-hdr">' +
        '<span class="inline-flex items-center gap-1.5">' +
        '<span class="icon-[lucide--bar-chart-2] size-3 shrink-0 opacity-75" aria-hidden="true"></span>' +
        '<span>Base Stats</span>' +
        '</span>' +
        (bst > 0 ? `<span class="v2-leg-stats-bst">BST ${bst}</span>` : '') +
        '</div>' +
        statPairs
          .map(([k, val]) => {
            const pct = Math.min(100, Math.max(4, Math.round((val / 160) * 100)));
            const col = classifyLegendStatColor(val);
            return (
              '<div class="gp-srow v2-leg-srow">' +
              `<b>${esc(k)}</b>` +
              `<span class="gp-sval"><span class="gp-snum">${val}</span></span>` +
              `<div class="gp-strack v2-sbar-track"><div class="gp-sfill v2-sbar-fill" style="width:${pct}%;background-color:${col}"></div></div>` +
              '</div>'
            );
          })
          .join('') +
        '</div>'
      : '';

  plate.innerHTML =
    '<div class="v2-leg-top-rule" aria-hidden="true"></div>' +
    '<div class="v2-leg-slash" aria-hidden="true"></div>' +
    '<div class="v2-leg-halftone" aria-hidden="true"></div>' +
    `<div class="v2-leg-bleed" aria-hidden="true">${esc(bleedText)}</div>` +
    '<div class="v2-leg-inner">' +
    '<div class="v2-leg-hdr">' +
    `<span class="v2-leg-kicker v2-mono">${esc(`LEGENDARY CLIMAX · ${staticZone.toUpperCase()}`)}</span>` +
    `<span class="v2-leg-pill v2-mono">${esc(pillLabel)}</span>` +
    '</div>' +
    '<div class="v2-leg-stage">' +
    '<div class="v2-leg-copy">' +
    '<div class="v2-leg-title-row">' +
    `<h3 class="v2-leg-title">${esc(speciesName)}</h3>` +
    (lvNum ? `<span class="gp-lv-pill v2-leg-lv-pill">Lv&nbsp;${esc(lvNum)}</span>` : '') +
    (bst > 0 ? `<span class="v2-leg-bst-pill v2-mono">BST ${bst}</span>` : '') +
    '</div>' +
    '<div class="v2-leg-header-meta" data-v2-leg-meta="1"></div>' +
    `<p class="v2-leg-story">${esc(storyText)}</p>` +
    `<p class="v2-leg-tip"><strong>Tactical Key:</strong> ${esc(tipText)}</p>` +
    '</div>' +
    statsCardHtml +
    `<div class="v2-leg-art-col" data-v2-leg-art="1">${artHtml}</div>` +
    '</div>' +
    '</div>' +
    buildTelemetryLedgerHtml({
      levelText: lvNum ? `LV <em>${esc(lvNum)}</em>` : '<em>STATIC</em>',
      levelSub: staticZone.toUpperCase(),
      statBigHtml: peak.bigHtml,
      statSub: primaryAbility,
      weakBigHtml: weak.countLabel,
      weakSub: weak.detailLabel,
      unlockBigHtml: unlockTele.bigHtml,
      unlockSub: unlockTele.sub,
    });

  const metaSlot = plate.querySelector<HTMLElement>('[data-v2-leg-meta]');
  if (metaSlot) {
    if (typesEl) {
      typesEl.classList.add('v2-leg-types', 'inline-flex', 'items-center', 'flex-wrap', 'gap-1');
      metaSlot.append(typesEl);
    }
    if (absEl) {
      absEl.classList.add('v2-leg-ab', 'gp-ab-line', 'text-[11.5px]', 'text-muted-foreground', 'leading-snug');
      metaSlot.append(absEl);
    }
    if (!metaSlot.hasChildNodes()) {
      metaSlot.remove();
    }
  }

  // Fallback to the pixel sprite only if no editorial artwork resolved
  if (!art && sprImg) {
    const artCol = plate.querySelector<HTMLElement>('[data-v2-leg-art]');
    if (artCol) {
      sprImg.classList.remove('dex-spr');
      sprImg.classList.add('v2-leg-art', 'is-staged', 'ed-pixel-sprite', 'w-28', 'h-28', 'object-contain');
      artCol.append(sprImg);
    }
  }

  card.replaceChildren(topbar, plate);
}

function upgradeLegendaryStaticMilestone(card: HTMLElement): void {
  if (card.dataset['edV2Legend'] === '1') {
    return;
  }

  const hero = card.querySelector<HTMLElement>('.gp-hero[data-dex]');
  const dexFromHero = Number.parseInt(hero?.dataset['dex'] || '', 10);
  const idMatch = /^static-(\d+)-/.exec(card.id || '');
  const dexNum = Number.isFinite(dexFromHero)
    ? dexFromHero
    : idMatch?.[1]
      ? Number.parseInt(idMatch[1], 10)
      : Number.NaN;
  const spriteKey = card.querySelector<HTMLImageElement>('img.gp-hero-spr')?.dataset['mon'] || '';
  const titleText =
    card.querySelector('.gp-banner h3')?.textContent?.trim() ||
    card.querySelector('.stk-ttl-txt')?.textContent?.trim() ||
    '';

  const art = resolveLegendaryArt(dexNum, spriteKey, titleText);
  if (!art) {
    return;
  }

  card.dataset['edV2Legend'] = '1';
  const dossier = LEGENDARY_DOSSIERS[art.slug];
  const doc = card.ownerDocument;

  const whereBtn = card.querySelector<HTMLElement>('.gp-banner .where-map-link');
  const whereText = whereBtn?.textContent?.trim() || 'SPECIAL ENCOUNTER';
  const whenText =
    card.querySelectorAll('.gp-claim-row')[1]?.querySelector('.gp-claim-v')?.textContent?.trim() ||
    'One-time encounter';
  const lvNum = card.querySelector('.gp-lv-pill')?.textContent?.replaceAll(/\D+/g, '') || '';

  const typeIds = parseTypesFromIcons(card.querySelector('.gp-hero') ?? card);
  const typeNames = typeIds.map((ti) => TYPES[ti]?.toUpperCase()).filter((v): v is string => Boolean(v));
  const weak = computeWeaknessTelemetry(typeIds);

  const statPairs: Array<readonly [string, number]> = [];
  card.querySelectorAll('.gp-sbox .gp-srow').forEach((row) => {
    const k = row.querySelector('b')?.textContent?.trim() || '';
    const v = Number.parseInt(row.querySelector('span')?.textContent?.trim() || '', 10);
    if (k && Number.isFinite(v)) {
      statPairs.push([k, v]);
    }
  });
  const peak = parsePeakStat(statPairs);
  const primaryAbility = card.querySelector('.gp-ab-line b')?.textContent?.trim().toUpperCase() || peak.label;

  const bleedText = dossier?.bleed ?? art.name.split(/\s+/)[0]?.toUpperCase() ?? 'LEGEND';
  const subParts = [dossier?.epithet ?? 'LEGENDARY STATIC ENCOUNTER'];
  if (typeNames.length > 0) {
    subParts.push(typeNames.join(' / '));
  }
  const wrapPolygon = getEditorialArtWrapPolygon(art.slug, 'right');
  const artStyleAttr = wrapPolygon ? ` style="shape-outside:${wrapPolygon};shape-margin:12px"` : '';

  const storyText =
    dossier?.story ??
    `A high-stakes static encounter with ${art.name} awaits at ${whereText}. Prepare status infliction, False Swipe, and Dusk or Timer Balls before engaging.`;
  const tipText =
    dossier?.tacticalTip ??
    'Save directly in front of the encounter, inflict paralysis or sleep on turn one, and keep your team healthy while stalling for capture.';
  const unlockTele = parseUnlockTelemetry(whenText, 'static', 'ONE-TIME ENCOUNTER');

  const plate = doc.createElement('div');
  plate.className = 'v2-leg-plate ed-grain v2-leg-spread';
  const staticTypeColor = typeIds[0] !== undefined ? TCOL[typeIds[0]] : undefined;
  if (staticTypeColor) {
    plate.style.setProperty('--leg-accent', staticTypeColor);
  }
  plate.innerHTML =
    '<div class="v2-leg-top-rule" aria-hidden="true"></div>' +
    '<div class="v2-leg-slash" aria-hidden="true"></div>' +
    '<div class="v2-leg-halftone" aria-hidden="true"></div>' +
    `<div class="v2-leg-bleed" aria-hidden="true">${esc(bleedText)}</div>` +
    '<div class="v2-leg-inner">' +
    '<div class="v2-leg-hdr">' +
    `<span class="v2-leg-kicker v2-mono">${esc(`LEGENDARY CLIMAX · ${whereText.toUpperCase()}`)}</span>` +
    `<span class="v2-leg-pill v2-mono">${esc(dossier?.pill ?? 'STATIC LEGENDARY')}</span>` +
    '</div>' +
    `<h3 class="v2-leg-title">${esc(titleText || art.name)}</h3>` +
    `<p class="v2-leg-sub v2-mono">${esc(subParts.join(' · '))}</p>` +
    '<div class="v2-leg-wrap">' +
    `<img class="v2-leg-art" src="${esc(getEditorialArtUrl(art.slug))}" alt="${esc(art.alt)}" width="248" height="248" loading="lazy" decoding="async"${artStyleAttr} onerror="this.hidden=true">` +
    `<p class="v2-leg-story">${esc(storyText)}</p>` +
    `<p class="v2-leg-tip"><strong>Tactical Key:</strong> ${esc(tipText)}</p>` +
    '<div class="v2-leg-loc-slot"></div>' +
    '</div>' +
    '</div>' +
    buildTelemetryLedgerHtml({
      levelText: lvNum ? `LV <em>${esc(lvNum)}</em>` : '<em>STATIC</em>',
      levelSub: 'ENCOUNTER LV',
      statBigHtml: peak.bigHtml,
      statSub: primaryAbility,
      weakBigHtml: weak.countLabel,
      weakSub: weak.detailLabel,
      unlockBigHtml: unlockTele.bigHtml,
      unlockSub: unlockTele.sub,
    });

  const locSlot = plate.querySelector<HTMLElement>('.v2-leg-loc-slot');
  if (whereBtn && locSlot) {
    locSlot.append(whereBtn);
  } else if (locSlot) {
    locSlot.remove();
  }

  const banner = card.querySelector<HTMLElement>(':scope > .gp-banner');
  if (banner) {
    banner.replaceWith(plate);
  } else {
    const topbar = card.querySelector<HTMLElement>(':scope > .gp-topbar');
    if (topbar) {
      topbar.after(plate);
    } else {
      card.prepend(plate);
    }
  }
  card.classList.add('v2-leg-host');
}

/**
 * Upgrades `.leg-dex-card` directory entries and featured legendary `.gift-page.is-static`
 * milestones into the V2 Legendary Climax Spread (`.v2-leg-plate.ed-grain`).
 */
export function upgradeLegendarySpreadsV2(root: ParentNode): void {
  if (isElement(root)) {
    if (root.matches('.leg-dex-card')) {
      upgradeLegendaryDirectoryCard(root as HTMLElement);
    }
    if (root.matches('.gift-page.is-static')) {
      upgradeLegendaryStaticMilestone(root as HTMLElement);
    }
  }
  root.querySelectorAll<HTMLElement>('.leg-dex-card').forEach((card) => {
    upgradeLegendaryDirectoryCard(card);
  });
  root.querySelectorAll<HTMLElement>('.gift-page.is-static').forEach((card) => {
    upgradeLegendaryStaticMilestone(card);
  });
}
