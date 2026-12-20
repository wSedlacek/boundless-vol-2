import campaign from '../../../research/snapshots/campaign_snapshot.json';
import { isHtmlInputElement } from './dom-guards';

const seasons = ['spring', 'summer', 'autumn', 'winter'];

export function remainingChance(rolls: Record<string, number>, used: ReadonlySet<string>) {
  return 1 - Object.entries(rolls).reduce((miss, [area, p]) => (used.has(area) ? miss : miss * (1 - p)), 1);
}

export function remainingPrizes(won: (id: number) => boolean) {
  const groups = new Map<string, typeof campaign.prizes>();
  for (const row of campaign.prizes) {
    // Only the three starter branches share a reward. Rematches can share names and items.
    const key = [817, 818, 819].includes(row.id) ? 'school-shauna' : String(row.id);
    const group = groups.get(key) ?? [];
    group.push(row);
    groups.set(key, group);
  }
  return [...groups.values()].flatMap((group) => (group.some((row) => won(row.id)) ? [] : group.slice(0, 1)));
}

export function openingAdvice(team: ReadonlySet<string>, used: ReadonlySet<string>) {
  const tips = [];
  if (team.has('Tepig')) {
    if (team.has('Smoliv')) {
      tips.push('Switch Smoliv into Water attacks aimed at Tepig.');
    } else if (!used.has('Route 19')) {
      tips.push('Smoliv on Route 19 resists Water attacks aimed at Tepig.');
    }
  }
  if (team.has('Snivy') || team.has('Oshawott')) {
    if (team.has('Mareep')) {
      tips.push('Use Mareep against Flying types and slow fast opponents with Thunder Wave.');
    } else if (!used.has('Floccesy Ranch')) {
      tips.push('Look for Mareep at Floccesy Ranch for Flying coverage and speed control.');
    }
  }
  if (team.has('Wooloo')) {
    tips.push('Keep Tackle alongside Double Kick at Lv 13. Avoid contact against Stufful.');
  }
  if (team.has('Purrloin')) {
    tips.push('Snarl at Lv 11 lowers Special Attack. Use Bite at Lv 12 for physical damage.');
  }
  return tips;
}

export function mountPlanner(
  root: HTMLElement | null,
  profile: string,
  next: number,
  won: (id: number) => boolean,
  esc: (s: string) => string,
  party: string[],
  team: ReadonlySet<string>,
  trainers: Record<string, { loc?: string }>,
) {
  if (!root) {
    return;
  }
  const key = 'vol2-used-areas-' + profile;
  const legacyKey = 'redux-used-areas-' + profile;
  const used = new Set<string>();
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(key) ?? localStorage.getItem(legacyKey) ?? '[]');
    if (Array.isArray(saved)) {
      for (const area of saved) {
        if (typeof area === 'string') {
          used.add(area);
        }
      }
    }
  } catch {
    /* Storage may be unavailable. */
  }
  const prizes = remainingPrizes(won);
  const rewardList = (entries: typeof prizes) =>
    entries
      .map((r) => {
        const label = trainers[r.id]
          ? `<button type="button" class="underline" data-trainer-link="${r.id}">${esc(r.name)}</button>`
          : esc(r.name);
        const location = r.location || trainers[r.id]?.loc || 'Trainer #' + r.id;
        return `<p class="my-2"><b>${esc(r.prize)}</b> · ${label} · ${esc(location)}</p>`;
      })
      .join('');
  root.innerHTML = `<details><summary class="cursor-pointer font-bold">Plan encounters &amp; trainer rewards</summary>
  ${party.length ? '<h4 class="mt-3 font-bold">Party moves through the current cap · staying in this form</h4>' + party.map((line) => '<p>' + esc(line) + '</p>').join('') : ''}
  <div class="flex flex-wrap gap-3 my-3"><label>Gym <select>${campaign.gyms.map((g, i) => `<option ${i === next ? 'selected' : ''}>${esc(g.name)}</option>`).join('')}</select></label>
  <label>Season <select>${seasons.map((s) => `<option>${s}</option>`).join('')}</select></label></div>
  <p data-advice class="my-2"></p><div data-options></div><div aria-live="polite" class="font-bold my-2"></div>
  <p class="pf-muted">Check areas already used. Each remaining area gets one ordinary grass roll with a regular ability. Only listed counters count. Optional routes are included and Johto branches are pooled. Check access and badge cap before planning a catch.</p>
  <details class="mt-3"><summary class="cursor-pointer font-bold">Trainer rewards · ${prizes.length} battles without a recorded win</summary>
  <p class="pf-muted">Uses save and tracker wins across the campaign. Story branches and later locations may be unavailable.</p>
  ${rewardList(prizes.filter((r) => r.location))}
  <details><summary class="cursor-pointer font-bold">Inherited trainer rewards</summary>
  <p class="pf-muted">Includes alternate rosters and rematches. A prize in trainer data does not establish story access.</p>
  ${rewardList(prizes.filter((r) => !r.location))}</details></details></details>`;
  const [gym, season] = root.querySelectorAll('select');
  const choices = root.querySelector<HTMLElement>('[data-options]');
  const result = root.querySelector<HTMLElement>('[aria-live]');
  if (!gym || !season || !choices || !result) {
    return;
  }
  const update = () => {
    const data = campaign.gyms[gym.selectedIndex];
    if (!data) {
      return;
    }
    const rolls = data.seasons[season.selectedIndex] as Record<string, number>;
    choices.innerHTML =
      data.answers
        .filter((a) => a.seasons.includes(season.value))
        .map(
          (a) =>
            `<p class="mb-2"><b>${esc(a.recruit === a.species ? a.species : a.recruit + ' into ' + a.species)}</b> · Prepared at Lv ${a.level}${a.ability ? ' · ' + esc(a.ability) : ''} · ${esc(a.area)} (${esc(a.method)})</p>`,
        )
        .join('') +
      '<h4 class="font-bold mt-3">Used areas</h4>' +
      [
        ...new Set([
          ...Object.keys(rolls),
          ...data.answers.filter((a) => a.seasons.includes(season.value)).map((a) => a.area),
        ]),
      ]
        .map(
          (area) =>
            `<label class="block py-1"><input type="checkbox" value="${esc(area)}" ${used.has(area) ? 'checked' : ''}> ${esc(area)} · ${rolls[area] ? +(100 * rolls[area]).toFixed(2) + '%' : 'outside grass sample'}</label>`,
        )
        .join('');
    const recalculate = () => {
      const advice = root.querySelector<HTMLElement>('[data-advice]');
      if (advice) {
        advice.textContent = gym.selectedIndex === 0 ? openingAdvice(team, used).join(' ') : '';
      }
      result.textContent =
        (100 * remainingChance(rolls, used)).toFixed(2) +
        '% chance of at least one listed counter from unused grass areas';
    };
    recalculate();
    choices.onchange = (e) => {
      if (!isHtmlInputElement(e.target)) {
        return;
      }
      if (e.target.checked) {
        used.add(e.target.value);
      } else {
        used.delete(e.target.value);
      }
      try {
        localStorage.setItem(key, JSON.stringify([...used]));
      } catch {
        /* Session only. */
      }
      recalculate();
    };
  };
  gym.onchange = season.onchange = update;
  update();
}
