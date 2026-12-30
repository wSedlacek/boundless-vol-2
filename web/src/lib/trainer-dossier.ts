import { esc } from './text-utils';
import { genderSigns } from './gender-signs';
import type { DexEntry, Difficulty, GymBadgeMeta, TrainerMon, TrainerRec } from './types';

export const STAT_LABELS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

interface FormatMeta {
  key: 'single' | 'double' | 'triple' | 'rotation';
  label: string;
  cls: string;
  accent: string;
}

export function getFormatMeta(rawFormat: string | undefined, isMajorBoss = false): FormatMeta {
  const k = String(rawFormat || 'Single')
    .trim()
    .toLowerCase();

  if (k === 'double') {
    return { key: 'double', label: 'Double', cls: 'f-double', accent: '#8b5cf6' };
  }

  if (k === 'triple') {
    return { key: 'triple', label: 'Triple', cls: 'f-triple', accent: '#e11d48' };
  }

  if (k === 'rotation') {
    return { key: 'rotation', label: 'Rotation', cls: 'f-rotation', accent: '#0d9488' };
  }

  return {
    key: 'single',
    label: 'Single',
    cls: 'f-single',
    accent: isMajorBoss ? '#f59e0b' : '#3b82f6',
  };
}

export function sanitizeTrainerLabel(s: string | undefined): string {
  return genderSigns(String(s || ''));
}

export function dexKicker(
  tm:
    | Readonly<{
        kind?: string;
        isEgg?: boolean;
        cat?: string;
        title?: string;
        tr?: string;
        md?: string;
        nat?: string;
        liveBattle?: boolean;
      }>
    | null
    | undefined,
  category?: string,
): string {
  if (!tm) {
    return category?.toUpperCase() || 'POKÉDEX';
  }
  if (tm.kind === 'gift') {
    return tm.isEgg ? 'MYSTERY GIFT EGG' : 'MYSTERY GIFT';
  }
  if (tm.kind === 'static') {
    return String(tm.cat || tm.title || 'STATIC ENCOUNTER').toUpperCase();
  }
  if (tm.kind === 'trade') {
    return `IN-GAME TRADE · ${String(tm.nat || 'HARDY').toUpperCase()}`;
  }
  if (tm.kind === 'party') {
    return `${sanitizeTrainerLabel(tm.tr || 'ACTIVE PARTY').toUpperCase()} · ${String(tm.nat || 'HARDY').toUpperCase()}`;
  }
  const trLabel = sanitizeTrainerLabel(tm.tr || 'Opponent').toUpperCase();
  const sub = String(tm.md || (tm.liveBattle ? 'Live Battle' : '')).trim();
  return sub ? `${trLabel} · ${sub.toUpperCase()}` : trLabel;
}

export function cleanTrainerName(rawName: string | undefined): string {
  return genderSigns(String(rawName || ''))
    .replace(/\s*\((?:Normal|Challenge)\)\s*$/i, '')
    .trim();
}

export function cleanTrainerRole(rawRole: string | undefined): string {
  return (
    String(rawRole || 'Trainer')
      .replace(/\s*·\s*(?:Easy|Normal|Challenge)\s*$/i, '')
      .trim() || 'Trainer'
  );
}

export function findTrainerBadge(tr: TrainerRec | undefined, gymBadges: Array<GymBadgeMeta>): GymBadgeMeta | null {
  if (!tr || !Array.isArray(gymBadges) || gymBadges.length === 0) {
    return null;
  }

  const anchor = String(tr.a || '').toLowerCase();
  const role = String(tr.r || '').toLowerCase();

  for (const b of gymBadges) {
    if (b.boss && anchor === `boss-${String(b.boss).toLowerCase()}`) {
      return b;
    }

    if (b.name && role.includes(String(b.name).toLowerCase())) {
      return b;
    }
  }

  return null;
}

export function resolveDifficultyTid(
  tidStr: string,
  targetDiff: Difficulty,
  trainers: Record<string, TrainerRec>,
): string {
  const cur = trainers[tidStr];

  if (!cur) {
    return tidStr;
  }

  const curName = String(cur.n || '');
  const isChalNamed = /\(Challenge\)\s*$/i.test(curName);
  const isNormNamed = /\(Normal\)\s*$/i.test(curName);

  if (!isChalNamed && !isNormNamed) {
    return tidStr;
  }

  const wantChallenge = targetDiff === 'challenge';

  if ((wantChallenge && isChalNamed) || (!wantChallenge && isNormNamed)) {
    return tidStr;
  }

  const baseName = cleanTrainerName(curName).toLowerCase();
  const curAnchor = String(cur.a || '');
  const wantSuffix = wantChallenge ? '(challenge)' : '(normal)';

  let anchorFallback = '';
  for (const [id, rec] of Object.entries(trainers)) {
    if (id === tidStr || !rec) {
      continue;
    }

    const rn = String(rec.n || '').toLowerCase();

    if (!rn.endsWith(wantSuffix)) {
      continue;
    }

    if (cleanTrainerName(rec.n).toLowerCase() === baseName) {
      return id;
    }

    if (!anchorFallback && curAnchor && rec.a && rec.a === curAnchor) {
      anchorFallback = id;
    }
  }

  return anchorFallback || tidStr;
}

interface NatureHint {
  name: string;
  boost: string;
  drop: string;
  summary: string;
}

export function formatNatureHint(nat: string | undefined, pi: number | undefined, mi: number | undefined): NatureHint {
  const name = String(nat || 'Hardy').trim() || 'Hardy';
  const hasBoost = typeof pi === 'number' && pi >= 1 && pi <= 5;
  const hasDrop = typeof mi === 'number' && mi >= 1 && mi <= 5 && mi !== pi;
  const boost = hasBoost ? (STAT_LABELS[pi] ?? '') : '';
  const drop = hasDrop ? (STAT_LABELS[mi] ?? '') : '';

  return {
    name,
    boost,
    drop,
    summary: boost && drop ? `+${boost} −${drop}` : 'Neutral',
  };
}

// Defensive multiplier modifiers for active battle abilities
const ABILITY_IMMUNITY_TYPE: Record<string, string> = {
  levitate: 'Ground',
  eelevate: 'Ground',
  eartheater: 'Ground',
  flashfire: 'Fire',
  wellbakedbody: 'Fire',
  waterabsorb: 'Water',
  stormdrain: 'Water',
  dryskin: 'Water',
  stormcommander: 'Water',
  voltabsorb: 'Electric',
  lightningrod: 'Electric',
  motordrive: 'Electric',
  thunderfist: 'Electric',
  sapsipper: 'Grass',
};

const ABILITY_TYPE_MULT: Record<string, Record<string, number>> = {
  thickfat: { Fire: 0.5, Ice: 0.5 },
  heatproof: { Fire: 0.5 },
  waterbubble: { Fire: 0.5 },
  purifyingsalt: { Ghost: 0.5 },
  dryskin: { Fire: 1.25 },
  fluffy: { Fire: 2 },
};

export interface MonDefenseProfile {
  mults: Array<number>;
  quadWeak: Array<number>;
  doubleWeak: Array<number>;
  weakAll: Array<{ ti: number; mult: number }>;
  immunities: Array<number>;
}

export function computeMonDefense(
  monTypes: Array<number>,
  abilityName: string | undefined,
  typeNames: Array<string>,
  typeEff: Array<number>[],
): MonDefenseProfile {
  const abKey = String(abilityName || '')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]/g, '');

  const immuneType = ABILITY_IMMUNITY_TYPE[abKey] || '';
  const multOverrides = ABILITY_TYPE_MULT[abKey] || null;

  const mults: Array<number> = [];
  const quadWeak: Array<number> = [];
  const doubleWeak: Array<number> = [];
  const weakAll: Array<{ ti: number; mult: number }> = [];
  const immunities: Array<number> = [];

  for (let atk = 0; atk < typeNames.length; atk++) {
    const atkName = typeNames[atk];
    let mult = 1;

    if (immuneType && atkName === immuneType) {
      mult = 0;
    } else {
      const row = typeEff[atk];

      if (row) {
        for (const def of monTypes) {
          const v = row[def];

          if (typeof v === 'number') {
            mult *= v;
          }
        }
      }

      if (atkName && multOverrides && typeof multOverrides[atkName] === 'number') {
        mult *= multOverrides[atkName];
      }
    }

    mults.push(mult);

    if (mult === 0) {
      immunities.push(atk);
    } else if (mult >= 3.5) {
      quadWeak.push(atk);
      weakAll.push({ ti: atk, mult });
    } else if (mult >= 1.9) {
      doubleWeak.push(atk);
      weakAll.push({ ti: atk, mult });
    }
  }

  weakAll.sort((a, b) => b.mult - a.mult || a.ti - b.ti);

  return { mults, quadWeak, doubleWeak, weakAll, immunities };
}

interface TeamWeaknessSummary {
  ti: number;
  count: number;
  quadCount: number;
  targets: Array<{ name: string; mult: number }>;
}

export interface TeamScoutingSummary {
  count: number;
  minLv: number;
  maxLv: number;
  avgBst: number;
  minSpe: number;
  maxSpe: number;
  fastestName: string;
  hasMega: boolean;
  hasShiny: boolean;
  hasDiffScaling: boolean;
  weaknesses: Array<TeamWeaknessSummary>;
  monDefenses: Array<MonDefenseProfile>;
}

export interface DossierMonInput {
  k: string;
  tm: TrainerMon;
  p: DexEntry | undefined;
}

export function computeTeamScouting(
  mons: Array<DossierMonInput>,
  typeNames: Array<string>,
  typeEff: Array<number>[],
  hasPairedDiff = false,
): TeamScoutingSummary {
  let minLv = Infinity;
  let maxLv = 0;
  let bstSum = 0;
  let bstCnt = 0;
  let minSpe = Infinity;
  let maxSpe = 0;
  let fastestName = '';
  let hasMega = false;
  let hasShiny = false;
  let hasDiffScaling = hasPairedDiff;

  const weakByType = new Map<number, TeamWeaknessSummary>();
  const monDefenses: Array<MonDefenseProfile> = [];

  for (const { tm, p } of mons) {
    if (!p) {
      monDefenses.push({ mults: [], quadWeak: [], doubleWeak: [], weakAll: [], immunities: [] });
      continue;
    }

    const lv = Number(tm.lv) || 0;

    if (lv > 0) {
      if (lv < minLv) {
        minLv = lv;
      }

      if (lv > maxLv) {
        maxLv = lv;
      }
    }

    const bst = Number((p as any).st?.[6] ?? (Array.isArray(p.bs) ? p.bs.reduce((a, b) => a + b, 0) : 0));

    if (bst > 0) {
      bstSum += bst;
      bstCnt += 1;
    }

    const spe = Number(tm.st?.[5] ?? 0);

    if (spe > 0) {
      if (spe < minSpe) {
        minSpe = spe;
      }

      if (spe > maxSpe) {
        maxSpe = spe;
        fastestName = p.n;
      }
    }

    if (tm.mg) {
      hasMega = true;
    }

    if ((tm as any).sh) {
      hasShiny = true;
    }

    if ((tm.dd && tm.dd !== 0) || (Array.isArray(tm.tr3) && tm.tr3.length === 3)) {
      hasDiffScaling = true;
    }

    const def = computeMonDefense(p.t || [], tm.ab, typeNames, typeEff);
    monDefenses.push(def);

    for (const w of def.weakAll) {
      let rec = weakByType.get(w.ti);

      if (!rec) {
        rec = { ti: w.ti, count: 0, quadCount: 0, targets: [] };
        weakByType.set(w.ti, rec);
      }

      rec.count += 1;

      if (w.mult >= 3.5) {
        rec.quadCount += 1;
      }

      rec.targets.push({ name: p.n, mult: w.mult });
    }
  }

  const validCount = mons.filter((m) => Boolean(m.p)).length;
  const minThreshold = validCount >= 3 ? 2 : 1;

  let weaknesses = [...weakByType.values()]
    .filter((w) => w.count >= minThreshold)
    .sort((a, b) => {
      const scoreA = a.count * 2 + a.quadCount;
      const scoreB = b.count * 2 + b.quadCount;

      return scoreB - scoreA || b.count - a.count || b.quadCount - a.quadCount || a.ti - b.ti;
    })
    .slice(0, 5);

  // Fallback for balanced 3+ teams where no single type hits 2+ mons: show top 4x or single-target threats
  if (weaknesses.length === 0 && weakByType.size > 0) {
    weaknesses = [...weakByType.values()]
      .sort((a, b) => b.quadCount - a.quadCount || b.count - a.count || a.ti - b.ti)
      .slice(0, 4);
  }

  return {
    count: validCount,
    minLv: minLv === Infinity ? 0 : minLv,
    maxLv,
    avgBst: bstCnt > 0 ? Math.round(bstSum / bstCnt) : 0,
    minSpe: minSpe === Infinity ? 0 : minSpe,
    maxSpe,
    fastestName,
    hasMega,
    hasShiny,
    hasDiffScaling,
    weaknesses,
    monDefenses,
  };
}

// The dossier uses the evolved stats for stone holders. Sand Rush and similar
// abilities belong to the original form, so derive its Speed separately.
export function speedNotes(
  mon: Pick<TrainerMon, 'st' | 'ab' | 'it' | 'mg' | 'preMegaSpe' | 'lv' | 'iv' | 'ev' | 'pi' | 'mi'>,
  stickyWeb = false,
  tailwind = false,
  trickRoom = false,
): string {
  const speed = mon.st[5];
  if (!speed) {
    return '';
  }
  const notes = [mon.mg ? `Mega Speed ${speed}` : `Speed ${speed}`];
  let original = speed;
  if (mon.mg) {
    if (!mon.preMegaSpe) {
      return notes[0] ?? '';
    }
    const value = 2 * mon.preMegaSpe + (mon.iv[5] ?? 0) + Math.floor((mon.ev[5] ?? 0) / 4);
    const raw = Math.floor((value * mon.lv) / 100) + 5;
    original = Math.floor((raw * (mon.pi === 5 ? 110 : mon.mi === 5 ? 90 : 100)) / 100);
    notes.unshift(`Before Mega ${original}`);
  }
  const trigger = speedTriggers.get(mon.ab);
  if (trigger) {
    notes.splice(1, 0, `${trigger} ${original * 2}`);
  }
  const target = mon.it === 'Choice Scarf' ? Math.floor(speed * 1.5) : speed;
  if (target !== speed) {
    notes.push(`With Scarf ${target}`);
  }
  if (tailwind) {
    notes.push(`Tailwind ${target * 2}`);
  }
  if (trickRoom) {
    notes.push('Trick Room favors slower moves at equal priority');
  }
  if (mon.ab === 'Intimidate') {
    notes.push('Lowers Attack on entry');
  }
  if (mon.ab === 'Competitive' || mon.ab === 'Defiant') {
    notes.push('Intimidate can trigger a boost');
  }
  // A grounded switch at −1 must beat the displayed target, not tie it.
  if (stickyWeb) {
    notes.push(`To outspeed at −1, bring ${Math.ceil((target + 1) * 1.5)} Speed`);
  }
  return notes.join(' · ');
}

const speedTriggers = new Map([
  ['Sand Rush', 'In sand'],
  ['Swift Swim', 'In rain'],
  ['Chlorophyll', 'In sun'],
  ['Slush Rush', 'In hail'],
  ['Surge Surfer', 'On Electric Terrain'],
  ['Unburden', 'After item loss'],
]);

export function trainerAdvice(watch: NonNullable<TrainerMon['tough']>, difficulty: Difficulty) {
  if (difficulty !== 'challenge') {
    return esc(watch.tip ?? '');
  }
  const details = [watch.plan, ...watch.responses].map((text) => `<span>${esc(text)}</span>`).join(' ');
  return `<strong>${esc(watch.title)}</strong> ${details}`;
}

export function rosterKeys(tid: string | number, lookup: (key: string) => TrainerMon | undefined) {
  return Array.from({ length: 6 }, (_, slot) => `${tid}:${slot}`).filter((key) => lookup(key));
}

export function partySlots(keys: string[], challenge: boolean, lookup: (key: string) => TrainerMon | undefined) {
  const lead = keys[0] ? lookup(keys[0]) : undefined;
  const alternate = challenge && lead?.challengeParty;
  const slots = alternate ? rosterKeys(alternate, lookup) : keys;
  return slots.flatMap((k) => {
    const mon = lookup(k);
    if (!mon) {
      return [];
    }
    // The battle still uses the map trainer for level scaling and progress.
    return [{ k, mon: alternate ? { ...mon, tid: lead.tid, dd: lead.dd ?? 0 } : mon }];
  });
}
