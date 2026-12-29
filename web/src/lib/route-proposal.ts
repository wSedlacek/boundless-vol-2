import { t } from './i18n';
import rules from '../../../data/unwritten/base/route_tactics.json';
import hits from '../../../data/unwritten/base/move_hits.json';
import type { CalcSideState } from './damage-calc';
import { calculateDamage, computeAllRawStats } from './damage-calc';
import type { DexEntry } from './types';

type TacticRequirement = { species: string; moves: string[]; ability?: string; item?: string };
export const routeTactics: Readonly<Record<string, TacticRequirement[]>> = rules;
const tactics = routeTactics;
const fixed: Record<string, number> = hits.fixed;

export interface Member {
  species: string;
  form?: number;
  ability: string;
  level: number;
  item?: string;
  moves: string[];
  shiny?: boolean;
  ivs?: number;
}
export interface Proposal {
  id: number;
  pokemon: Member[];
  mode?: 'Challenge';
}
export interface Route extends Omit<Proposal, 'mode'> {
  name: string;
  role: string;
  battle_format: string;
  split?: number;
  lesson?: { lesson: string; mechanic: string };
  victory_item?: string;
  challenge?: {
    tier?: string;
    window?: string;
    sets: { moves: string[]; item: string }[];
    plan: string;
    responses: string[];
  };
}
export const minimum: Record<string, number> = { Single: 1, Double: 2, Triple: 3, Rotation: 3 };
export const key = (s: string) => s.toLowerCase().replaceAll(/[^a-z0-9]/g, '');
export function draft(route: Route, challenge = false): Proposal {
  const pokemon = route.pokemon.map((mon, i) => {
    const edit = challenge ? route.challenge?.sets[i] : undefined;
    const copy = { ...mon, ...edit, moves: [...(edit ?? mon).moves] };
    if (!copy.item) {
      delete copy.item;
    }
    return copy;
  });
  return challenge ? { id: route.id, mode: 'Challenge', pokemon } : { id: route.id, pokemon };
}
export function readProposal(raw: string, routes: Route[]): Proposal {
  const p: Proposal = JSON.parse(raw);
  const route = routes.find((t) => t.id === p?.id);
  if (
    !route ||
    Object.keys(p).some((k) => !['id', 'pokemon', 'mode'].includes(k)) ||
    ('mode' in p && (p.mode !== 'Challenge' || !route.challenge))
  ) {
    throw new Error(t('proposal.trainer'));
  }
  if (
    !Array.isArray(p.pokemon) ||
    p.pokemon.length < (minimum[route.battle_format] ?? 1) ||
    p.pokemon.length > 5 ||
    (route.battle_format === 'Double' && p.pokemon.length % 2 !== 0)
  ) {
    throw new Error(t('proposal.size'));
  }
  for (const [i, m] of p.pokemon.entries()) {
    if (
      !m ||
      Object.keys(m).some(
        (k) => !['species', 'ability', 'level', 'item', 'moves', 'form', 'shiny', 'ivs'].includes(k),
      ) ||
      !Number.isInteger(m.level) ||
      m.level < 1 ||
      m.level > 100 ||
      !Array.isArray(m.moves) ||
      !m.moves.length ||
      m.moves.length > 4 ||
      new Set(m.moves.map((v) => (typeof v === 'string' ? key(v) : ''))).size !== m.moves.length ||
      ![m.species, m.ability, ...m.moves, ...('item' in m ? [m.item] : [])].every(
        (v) => typeof v === 'string' && v.trim(),
      ) ||
      ('shiny' in m && typeof m.shiny !== 'boolean') ||
      [m.form, m.ivs].some((n) => n !== undefined && (!Number.isInteger(n) || n < 0 || n > 255))
    ) {
      throw new Error('Check the level, fields and distinct moves for slot ' + (i + 1) + '.');
    }
    const base = route.pokemon[i];
    if (
      route.challenge &&
      (!base ||
        route.pokemon.length !== p.pokemon.length ||
        m.species !== base.species ||
        (m.form ?? 0) !== (base.form ?? 0) ||
        m.ability !== base.ability ||
        m.level !== base.level ||
        m.shiny !== base.shiny ||
        m.ivs !== base.ivs)
    ) {
      throw new Error(t('proposal.paired'));
    }
  }
  if (route.challenge) {
    const opposite = draft(route, p.mode !== 'Challenge');
    const loadout = (m: Member) => JSON.stringify([key(m.item ?? ''), m.moves.map(key).sort()]);
    if (
      p.pokemon.every((m, i) => {
        const opp = opposite.pokemon[i];
        return opp !== undefined && loadout(m) === loadout(opp);
      })
    ) {
      throw new Error(t('proposal.change'));
    }
  }
  if (p.mode === 'Challenge') {
    const slots = tactics[p.id];
    if (slots?.length !== p.pokemon.length) {
      throw new Error(t('proposal.missing'));
    }
    for (const [i, rule] of slots.entries()) {
      const mon = p.pokemon[i];
      if (!mon) {
        throw new Error(t('proposal.missing'));
      }
      const missing = rule.moves.find((move) => !mon.moves.includes(move));
      if (
        missing ||
        (rule.item && rule.item !== mon.item) ||
        (rule.ability && rule.ability !== mon.ability) ||
        rule.species !== mon.species
      ) {
        throw new Error(
          'Slot ' +
            (i + 1) +
            ' needs ' +
            (missing || (rule.item !== mon.item && rule.item) || rule.ability || rule.species) +
            ' for the published tactic.',
        );
      }
    }
  }
  return p;
}
const spec = (entry: DexEntry) => ({ id: entry.d, name: entry.n, types: entry.t, baseStats: entry.st ?? entry.bs });

export function preview(mon: Member, p: DexEntry, target: DexEntry, moves: Record<string, unknown[]>) {
  const side = (entry: DexEntry, ability: string, item = ''): CalcSideState => ({
    personalIndex: entry.i,
    lv: mon.level,
    nat: 0,
    item: key(item),
    ab: ability,
    status: '',
    ivs: [15, 15, 15, 15, 15, 15],
    evs: [0, 0, 0, 0, 0, 0],
    stages: [0, 0, 0, 0, 0, 0],
    moveId: 0,
    moves: [],
    hpPct: 100,
  });
  const user = side(p, mon.ability, mon.item);
  const order = mon.moves.map(key);
  const rolls = Object.entries(moves)
    .filter(([, m]) => order.includes(key(String(m[0]))) && Number(m[3]) > 1)
    .sort(([, a], [, b]) => order.indexOf(key(String(a[0]))) - order.indexOf(key(String(b[0]))))
    .map(([id, m]) => {
      const name = String(m[0]);
      const mid = Number(id);
      if (mid === 809) {
        return name + ' fails against an itemless target';
      }
      const roll = (bp: number) =>
        calculateDamage(
          spec(p),
          user,
          spec(target),
          side(target, target.ab[0] ?? ''),
          { id: Number(id), name, type: Number(m[1]), cat: Number(m[2]), bp },
          {
            weather: '',
            terrain: '',
            crit: mid === 818,
            reflect: false,
            lightScreen: false,
            spread: false,
            helpingHand: false,
            gravity: false,
            tailwindA: false,
            tailwindB: false,
          },
        );
      const result = roll(Number(m[3]));
      const range = (lo: number, hi: number) =>
        ((100 * result.lo * lo) / result.maxHp).toFixed(1) +
        '–' +
        ((100 * result.hi * hi) / result.maxHp).toFixed(1) +
        '%';
      const linked = key(mon.ability) === 'skilllink';
      const variable = hits.variable.includes(mid);
      const max = fixed[id] ?? (variable ? 5 : mid === 860 ? 10 : 1);
      const min = linked ? max : variable ? 2 : mid === 860 ? 1 : max;
      const perHit = range(1, 1);
      if (mid === 167 || mid === 813) {
        // Recalculate each strike so rounding and Technician use its actual power.
        const strikes = [result, roll(Number(m[3]) * 2), roll(Number(m[3]) * 3)];
        const pct = (hp: number) => ((100 * hp) / result.maxHp).toFixed(1);
        const parts = strikes.map((hit) => pct(hit.lo) + '–' + pct(hit.hi) + '%');
        const low = linked ? strikes.reduce((sum, hit) => sum + hit.lo, 0) : result.lo;
        const high = strikes.reduce((sum, hit) => sum + hit.hi, 0);
        return (
          name +
          ' ' +
          parts.join(' / ') +
          ' · ' +
          pct(low) +
          '–' +
          pct(high) +
          '% total (' +
          (linked ? '3' : '1–3') +
          ' hits)'
        );
      }
      if (max === 1) {
        return name + ' ' + perHit + (mid === 660 || mid === 252 ? ' on entry only' : '');
      }
      const count = min === max ? String(max) : min + '–' + max;
      return name + ' ' + perHit + ' per hit · ' + range(min, max) + ' total (' + count + ' hits)';
    });
  return { stats: computeAllRawStats(spec(p), user).join(' / '), rolls };
}
