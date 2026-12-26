import { guideData } from './vol3-guide-data';
import campaign from '../../../research/snapshots/campaign_snapshot.json';
import type { GuideEdition } from './state.svelte';
import type { Starter } from './types';
import { LEVEL_CAP_ROWS, VOL3_ACT2_LEVEL_CAP_ROWS, VOL3_BW1_LEVEL_CAP_ROWS } from './level-caps-data';
import { trilogyMethods } from './vol3-lookup';
import { bossAnchorId } from './vol3-anchors';
import { dreamyardGift, DREAMYARD_GIFT } from './vol3-starters';
import { buildChapterTimeline } from './vol3-timeline';
import {
  VOL3_HILBERT_CHAPTERS,
  VOL3_JOHTO_ROUTES,
  VOL3_PLANNER_AREAS,
  cleanVol3DisplayName,
  getVol3BossEditorial,
  getVol3SpeciesMeta,
  vol3MethodUnlockPhase,
} from './vol3-walkthrough';
import type { Vol3Bw1Route, Vol3EncounterEntry } from './vol3-walkthrough';

export const seasons = ['spring', 'summer', 'autumn', 'winter'];
type BaseGym = (typeof campaign.gyms)[number];
type Answer = BaseGym['answers'][number];
interface PlannerGym {
  name: string;
  answers: Answer[];
  seasons: Record<string, number>[];
  actOne?: boolean;
  anchor?: string;
  reward?: string;
  boss?: string;
}

const recruits: Record<string, string[]> = {
  Tranquill: ['Pidove'],
  Boldore: ['Roggenrola'],
  Krokorok: ['Sandile'],
  Palpitoad: ['Tympole'],
  Seismitoad: ['Tympole', 'Palpitoad'],
  Lilligant: ['Petilil'],
  Azumarill: ['Marill'],
  Blastoise: ['Squirtle', 'Wartortle'],
  Magnezone: ['Magnemite', 'Magneton'],
  Galvantula: ['Joltik'],
  Gigalith: ['Boldore', 'Roggenrola'],
  Piloswine: ['Swinub'],
  Jellicent: ['Frillish'],
  Chandelure: ['Litwick', 'Lampent'],
  Excadrill: ['Drilbur'],
  Darmanitan: ['Darumaka'],
  Scrafty: ['Scraggy'],
  Lucario: ['Riolu'],
  Mamoswine: ['Swinub', 'Piloswine'],
  Tinkaton: ['Tinkatink', 'Tinkatuff'],
  Weavile: ['Sneasel'],
};

function openingGyms(starter: Starter) {
  const gyms: PlannerGym[] = [];
  const routes: Vol3Bw1Route[] = [];
  for (const [chapterIndex, ch] of VOL3_HILBERT_CHAPTERS.entries()) {
    for (const item of buildChapterTimeline(ch)) {
      if (item.kind === 'route') {
        routes.push(item.route);
        continue;
      }
      if (item.kind !== 'boss' || !item.boss.id.startsWith('bw1_gym')) {
        continue;
      }
      const boss = item.boss;
      const meta = getVol3BossEditorial(boss.id);
      if (!meta) {
        continue;
      }
      const counters = new Map<string, string>();
      for (const plan of meta.plans) {
        for (const { species } of plan.counters) {
          for (const recruit of [species, ...(recruits[species] ?? [])]) {
            counters.set(recruit, species);
          }
        }
      }
      const answers: Answer[] = [];
      const rolls: Record<string, number> = {};
      function add(recruit: string, area: string, method: string, level: number) {
        const species = counters.get(recruit);
        if (!species || level > boss.cap) {
          return;
        }
        answers.push({ recruit, species, area, method, ability: '', seasons, level });
      }
      for (const route of routes) {
        const area = cleanVol3DisplayName(route.name);
        // Fennel gives Cut after the first badge. The monkey gift is outside the ruins.
        if (chapterIndex === 0 && area === 'Dreamyard') {
          continue;
        }
        for (const [method, entries] of Object.entries(route.methods)) {
          if (vol3MethodUnlockPhase(method, chapterIndex) !== 'now') {
            continue;
          }
          for (const slot of entries) {
            if (!counters.has(slot.species) || slot.maxLv > boss.cap) {
              continue;
            }
            add(slot.species, area, method, slot.maxLv);
            if (method === 'Grass') {
              rolls[area] = (rolls[area] ?? 0) + slot.rate / 100;
            }
          }
        }
      }
      const gift = ch.editorial.gifts?.find((g) => g.id === DREAMYARD_GIFT);
      const pick = dreamyardGift(starter);
      for (const species of gift?.species ?? []) {
        if (gift && (!pick || species.toLowerCase() === pick)) {
          const partner = (['snivy', 'tepig', 'oshawott'] as const).find(
            (s) => dreamyardGift(s) === species.toLowerCase(),
          );
          const method = partner ? 'Gift · ' + partner.charAt(0).toUpperCase() + partner.slice(1) : 'Gift';
          add(species, 'Dreamyard', method, gift.level);
        }
      }
      for (const source of VOL3_HILBERT_CHAPTERS.flatMap((c) => c.statics)) {
        if (!source.requiresBw1Clear && source.minBadges <= boss.split) {
          add(source.species, source.location, 'Static', source.level);
        }
      }
      gyms.push({
        name: 'I · ' + meta.displayName,
        actOne: true,
        answers,
        seasons: seasons.map(() => rolls),
        anchor: bossAnchorId(boss.name),
        boss: boss.id,
        reward: meta.rewardText,
      });
    }
  }
  return gyms;
}

function chance(pool: readonly Vol3EncounterEntry[], answers: Answer[], season: string) {
  let percent = 0;
  for (const slot of pool) {
    const candidates = answers.filter(
      (a) =>
        a.seasons.includes(season) &&
        slot.maxLv <= a.level &&
        (a.recruit === slot.species || a.species === slot.species),
    );
    if (!candidates.length) {
      continue;
    }
    const abilities = getVol3SpeciesMeta(slot.species)?.abilities;
    for (const index of [0, 1]) {
      const ability = abilities?.[index] || abilities?.[0];
      if (candidates.some((a) => !a.ability || a.ability === ability)) {
        percent += slot.rate / 2;
      }
    }
  }
  return percent / 100;
}

const methodsByName: Record<string, string> = { grass: 'Grass', 'dark grass': 'Dark Grass' };
function laterGyms() {
  const active = new Map<string, NonNullable<ReturnType<typeof trilogyMethods.get>>>();
  return campaign.gyms.slice(0, 8).map((gym): PlannerGym => {
    for (const area of VOL3_PLANNER_AREAS) {
      const methods = trilogyMethods.get(area.encId);
      if (area.gym === gym.id && methods) {
        active.set(area.name, methods);
      }
    }
    // Several floors share a display name. An overlay only replaces its own table.
    const answers = gym.answers.flatMap((a) => {
      const source = guideData.plannerSources.find((s) => s.gym === gym.id && s.species === a.species);
      if (!source) {
        return [a];
      }
      if (trilogyMethods.get(source.encId)?.[methodsByName[a.method] ?? '']) {
        return [];
      }
      return [active.has(a.area) ? { ...a, area: source.location } : a];
    });
    for (const [area, methods] of active) {
      for (const [method, entries] of Object.entries(methods)) {
        for (const slot of entries) {
          const counter = gym.answers.find(
            (a) => slot.maxLv <= a.level && (a.recruit === slot.species || a.species === slot.species),
          );
          if (counter) {
            answers.push({ ...counter, recruit: slot.species, area, method: method.toLowerCase() });
          }
        }
      }
    }
    const rolls = seasons.map((season, i) => {
      const result: Record<string, number> = { ...gym.seasons[i] };
      for (const [name, methods] of active) {
        if (!methods['Grass']) {
          continue;
        }
        const p = chance(methods['Grass'], gym.answers, season);
        if (p) {
          result[name] = p;
        } else {
          if (!answers.some((answer) => answer.area === name && answer.method === 'grass')) {
            delete result[name];
          }
        }
      }
      return result;
    });
    return { name: 'II · ' + gym.name, answers, seasons: rolls };
  });
}

function johtoGyms() {
  return guideData.johtoAnswers.map(({ gym, cap, species }, index): PlannerGym => {
    const answers: Answer[] = [];
    const rolls: Record<string, number> = {};
    for (const route of VOL3_JOHTO_ROUTES.filter((r) => r.split <= index + 1)) {
      // One encounter covers every floor of a cave.
      const area = route.name.replace(/ \(.*$/, '').replace(/ (?:B?\dF|Main|Deep|Outside|Inside|North|South)$/, '');
      let share = 0;
      for (const [method, entries] of Object.entries(route.methods)) {
        // Morty's badge opens Surf.
        if (index === 0 && method.endsWith('Surf')) {
          continue;
        }
        for (const slot of entries.filter((e) => species.includes(e.species))) {
          if (!answers.some((a) => a.recruit === slot.species && a.area === area && a.method === method)) {
            answers.push({
              recruit: slot.species,
              species: slot.species,
              area,
              method,
              ability: '',
              seasons,
              level: cap,
            });
          }
          share += method === 'Grass' ? slot.rate / 100 : 0;
        }
      }
      if (share) {
        rolls[area] = Math.max(rolls[area] ?? 0, share);
      }
    }
    return { name: 'III · ' + gym, answers, seasons: seasons.map(() => rolls) };
  });
}

export function plannerGyms(edition: GuideEdition, starter: Starter): PlannerGym[] {
  return edition === 'vol3' ? [...openingGyms(starter), ...laterGyms(), ...johtoGyms()] : campaign.gyms;
}

export function plannerGymIndex(edition: GuideEdition, capIndex: number) {
  if (edition === 'vol2') {
    const row = LEVEL_CAP_ROWS[capIndex];
    const johto = row?.id.match(/^j-([0-7])$/);
    if (johto) {
      return 8 + Number(johto[1]);
    }
    return row?.region === 'Unova' ? Math.min(capIndex, 7) : 15;
  }
  const actTwo = capIndex - VOL3_BW1_LEVEL_CAP_ROWS.length;
  if (capIndex >= 0 && actTwo < 0) {
    return Math.min(capIndex, 7);
  }
  // Act II ends with the League. Act III opens with the eastern Unova prologue.
  const actThree = actTwo - VOL3_ACT2_LEVEL_CAP_ROWS.length;
  if (actTwo >= 0 && actThree < 0) {
    return 8 + Math.min(actTwo, 7);
  }
  return capIndex < 0 ? 23 : 16 + Math.min(Math.max(actThree - 1, 0), 7);
}
