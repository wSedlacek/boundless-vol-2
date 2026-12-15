/**
 * Profile Hub Enhancements Module (TypeScript):
 * - On-Page Profile Dashboard: 16-Badge Shelf, Living Dex Meter, Per-Gen (1–9) Interactive Dex,
 *   Smart Special Forms Checklist (Rotom, Arceus Plates, Silvally Memories, Mega/G-Max Gems, Zygarde),
 *   and Provisional Shiny Hunt Reconciliation.
 * - Real .sav Living Dex Organizer & Exporter UI (powered by living-dex.ts).
 * - Upgraded Gen 5 Damage Calc + Post-KO Switch-In AI Predictor UI (powered by battle-calc.ts).
 * - Shiny Hunt Pro: Gamepad/Controller binding, Custom Keybind, Multi-Hunt Parking / Paused Hunts.
 * - Favorite Shinies (up to 12) + Privacy Toggle for Trainer Card PNG Export.
 * - Transparent OBS Browser Source URL generator (overlay.html#...).
 * - Drag-and-drop + Alt+Left/Right Profile Tab Reordering.
 */
import {
  planLivingDexSort,
  exportLivingDexSave,
  type LivingDexPlan,
} from './living-dex';
import { ensureFacilitiesLoaded, getFacilitiesSync, type FacilityMon } from './extras-data';
import { evaluateNextStoryObjective } from './save-flags';
import { t, applyDomI18n } from './i18n';

const TAB_ORDER_KEY = 'bb2_pf_tab_order_v1';
const FAV_SHINIES_KEY = 'bb2_pf_fav_shinies_v1';
const SH_PRO_KEY = 'bb2_sh_pro_v1';

const UNOVA_BADGES = [
  { bit: 0, name: 'Basic', leader: 'Cheren', slug: 'boss-cheren', color: '#94a3b8' },
  { bit: 1, name: 'Toxic', leader: 'Roxie', slug: 'boss-roxie', color: '#a855f7' },
  { bit: 2, name: 'Insect', leader: 'Burgh', slug: 'boss-burgh', color: '#84cc16' },
  { bit: 3, name: 'Bolt', leader: 'Elesa', slug: 'boss-elesa', color: '#eab308' },
  { bit: 4, name: 'Quake', leader: 'Clay', slug: 'boss-clay', color: '#d97706' },
  { bit: 5, name: 'Jet', leader: 'Skyla', slug: 'boss-skyla', color: '#38bdf8' },
  { bit: 6, name: 'Legend', leader: 'Drayden', slug: 'boss-drayden', color: '#6366f1' },
  { bit: 7, name: 'Wave', leader: 'Marlon', slug: 'boss-marlon', color: '#0ea5e9' },
];

const JOHTO_BADGES = [
  { bit: 0, name: 'Zephyr', leader: 'Falkner', slug: 'boss-falkner', color: '#7dd3fc' },
  { bit: 1, name: 'Hive', leader: 'Bugsy', slug: 'boss-bugsy', color: '#a3e635' },
  { bit: 2, name: 'Plain', leader: 'Whitney', slug: 'boss-whitney', color: '#f472b6' },
  { bit: 3, name: 'Fog', leader: 'Morty', slug: 'boss-morty', color: '#8b5cf6' },
  { bit: 4, name: 'Storm', leader: 'Chuck', slug: 'boss-chuck', color: '#ef4444' },
  { bit: 5, name: 'Mineral', leader: 'Jasmine', slug: 'boss-jasmine', color: '#cbd5e1' },
  { bit: 6, name: 'Glacier', leader: 'Pryce', slug: 'boss-pryce', color: '#22d3ee' },
  { bit: 7, name: 'Rising', leader: 'Clair', slug: 'boss-clair', color: '#3b82f6' },
];

const GEN_RANGES: ReadonlyArray<[number, string, number, number]> = [
  [1, 'Gen 1 · Kanto', 1, 151],
  [2, 'Gen 2 · Johto', 152, 251],
  [3, 'Gen 3 · Hoenn', 252, 386],
  [4, 'Gen 4 · Sinnoh', 387, 493],
  [5, 'Gen 5 · Unova', 494, 649],
  [6, 'Gen 6 · Kalos', 650, 721],
  [7, 'Gen 7 · Alola', 722, 809],
  [8, 'Gen 8 · Galar/Hisui', 810, 905],
  [9, 'Gen 9 · Paldea', 906, 1025],
];

// Arceus Plates & Silvally Memories matching standard item names
const ARCEUS_PLATES = [
  'Flame Plate', 'Splash Plate', 'Zap Plate', 'Meadow Plate', 'Icicle Plate', 'Fist Plate',
  'Toxic Plate', 'Earth Plate', 'Sky Plate', 'Mind Plate', 'Insect Plate', 'Stone Plate',
  'Spooky Plate', 'Draco Plate', 'Dread Plate', 'Iron Plate', 'Pixie Plate',
];

const SILVALLY_MEMORIES = [
  'Fire Memory', 'Water Memory', 'Electric Memory', 'Grass Memory', 'Ice Memory', 'Fighting Memory',
  'Poison Memory', 'Ground Memory', 'Flying Memory', 'Psychic Memory', 'Bug Memory', 'Rock Memory',
  'Ghost Memory', 'Dragon Memory', 'Dark Memory', 'Steel Memory', 'Fairy Memory',
];

const NATURE_LIST = [
  'Hardy', 'Lonely', 'Brave', 'Adamant', 'Naughty',
  'Bold', 'Docile', 'Relaxed', 'Impish', 'Lax',
  'Timid', 'Hasty', 'Serious', 'Jolly', 'Naive',
  'Modest', 'Mild', 'Quiet', 'Bashful', 'Rash',
  'Calm', 'Gentle', 'Sassy', 'Careful', 'Quirky',
];

const CALC_ITEM_PRESETS: ReadonlyArray<[string, string]> = [
  ['', 'No Item'],
  ['Life Orb', 'Life Orb (1.3×)'],
  ['Choice Band', 'Choice Band (1.5× Atk)'],
  ['Choice Specs', 'Choice Specs (1.5× SpA)'],
  ['Choice Scarf', 'Choice Scarf (1.5× Spe)'],
  ['Expert Belt', 'Expert Belt (1.2× SE)'],
  ['Muscle Band', 'Muscle Band (1.1× Phys)'],
  ['Wise Glasses', 'Wise Glasses (1.1× Spec)'],
  ['Assault Vest', 'Assault Vest (1.5× SpD)'],
  ['Eviolite', 'Eviolite (1.5× Def/SpD)'],
  ['Leftovers', 'Leftovers (1/16 Heal)'],
  ['Focus Sash', 'Focus Sash (Survive 1HKO)'],
  ['Heavy-Duty Boots', 'Heavy-Duty Boots'],
  ['Loaded Dice', 'Loaded Dice (4–5 Hits)'],
  ['Charcoal', 'Charcoal (1.2× Fire)'],
  ['Mystic Water', 'Mystic Water (1.2× Water)'],
  ['Magnet', 'Magnet (1.2× Electric)'],
  ['Miracle Seed', 'Miracle Seed (1.2× Grass)'],
  ['Never-Melt Ice', 'Never-Melt Ice (1.2× Ice)'],
  ['Black Belt', 'Black Belt (1.2× Fighting)'],
  ['Soft Sand', 'Soft Sand (1.2× Ground)'],
  ['Sharp Beak', 'Sharp Beak (1.2× Flying)'],
  ['Twisted Spoon', 'Twisted Spoon (1.2× Psychic)'],
  ['Spell Tag', 'Spell Tag (1.2× Ghost)'],
  ['Dragon Fang', 'Dragon Fang (1.2× Dragon)'],
  ['Black Glasses', 'Black Glasses (1.2× Dark)'],
  ['Metal Coat', 'Metal Coat (1.2× Steel)'],
  ['Fairy Feather', 'Fairy Feather (1.2× Fairy)'],
  ['Light Ball', 'Light Ball (2× Pikachu)'],
  ['Thick Club', 'Thick Club (2× Marowak)'],
  ['Soul Dew', 'Soul Dew (1.2× Lati@s)'],
];

export interface ProfileEnhCtx {
  getPF: () => any;
  getSH: () => any;
  saveSH: () => void;
  shStep: (delta: number) => void;
  shRender: () => void;
  getLastSaveBytes: () => Uint8Array | null;
  getLastSaveName: () => string;
  getActiveParty: () => any[];
  getMergedCaughtSet: () => Set<number>;
  dexLookup: (sp: number, fm: number) => any;
  normSid: (raw: number) => number;
  PF_DATA: any;
  DEX: any[];
  DEX_BY_I: Record<number, any>;
  DEX_BY_DEXNUM: Record<number, any[]>;
  MOVES: Record<string, any>;
  TYPES: string[];
  TYPE_EFF: number[][];
  MON_IMG: Record<string, string>;
  getShinyImg: (s: string) => string;
  getTrainers: () => Record<string, any>;
  getTrainerMons: () => Record<string, any>;
  TRK: Record<string, any>;
  esc: (s: any) => string;
  tpill: (ti: number) => string;
  openDexModal: (i: number) => void;
  pfToast: (msg: string, kind?: string) => void;
  onLoadEnemyTeam?: (label: string, slots: Array<{
    pidx: number;
    name: string;
    lv: number;
    nat: number;
    ability: string;
    item: string;
    ivs: number[];
    evs: number[];
    moves: number[];
    fainted: boolean;
  }>) => void;
}

export function initProfileEnhancements(ctx: ProfileEnhCtx): {
  renderDashboard: () => void;
  renderShinyPro: () => void;
  renderLivingDexPanel: () => void;
  notifyTopbarSummary: () => void;
  loadFacilityTrainerIntoCalc: (venueId: string, trainerId: string) => void;
} {
  const w = window as any;

  // =========================================================================
  // 1. ON-PAGE PROFILE DASHBOARD (16-Badge Shelf, Living Dex, Per-Gen Dex, Smart Forms)
  // =========================================================================
  let dashGen = 1;
  let dashFilter: 'all' | 'caught' | 'missing' | 'shiny' = 'all';

  function computeLivingDexSet(): Set<number> {
    const PF = ctx.getPF();
    const set = new Set<number>();
    const scan = (m: any) => {
      if (!m || m.egg) return;
      const d = Number(m.species || 0);
      if (d >= 1 && d <= 1025) set.add(d);
    };
    for (const m of (PF.party || [])) scan(m);
    const boxes = PF.boxes || {};
    for (const bi of Object.keys(boxes)) {
      const b = boxes[bi];
      if (b && Array.isArray(b.mons)) {
        for (const m of b.mons) scan(m);
      }
    }
    return set;
  }

  function getProvisionalShinies(): Set<number> {
    const SH = ctx.getSH();
    const PF = ctx.getPF();
    const saveShinies = new Set<number>();
    const scan = (m: any) => { if (m && !m.egg && m.shiny) saveShinies.add(Number(m.species)); };
    for (const m of (PF.party || [])) scan(m);
    const boxes = PF.boxes || {};
    for (const bi of Object.keys(boxes)) {
      for (const m of (boxes[bi]?.mons || [])) scan(m);
    }
    const prov = new Set<number>();
    for (const h of (SH.history || [])) {
      if (h.speciesId && !saveShinies.has(Number(h.speciesId))) {
        prov.add(Number(h.speciesId));
      }
    }
    return prov;
  }

  function ownedItemNameSet(): Set<string> {
    const PF = ctx.getPF();
    const out = new Set<string>();
    const map = ctx.PF_DATA.itemsById || {};
    for (const iid of (PF.ownedItemIds || [])) {
      const rec = map[String(iid)];
      if (rec && rec[0]) out.add(String(rec[0]).toLowerCase());
    }
    return out;
  }

  function renderDashboard() {
    const root = document.getElementById('pf-dashboard-root');
    if (!root) return;
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const seen = new Set<number>([...(PF.seenIds || []), ...caught]);
    const living = computeLivingDexSet();
    const shinies = new Set<number>(PF.shinySpeciesIds || []);
    const provShinies = getProvisionalShinies();
    const itemNames = ownedItemNameSet();
    const hasSaveBag = Array.isArray(PF.ownedItemIds) && PF.ownedItemIds.length > 0;
    const uMask = Number(PF.unovaBadgeMask || 0);
    const jMask = Number(PF.johtoBadgeMask || 0);

    // 1. 16-Badge Visual Shelf
    const badgeTile = (b: typeof UNOVA_BADGES[0], mask: number, regionCls: string) => {
      const got = Boolean(mask & (1 << b.bit)) || Boolean(ctx.TRK['boss:' + b.slug]);
      return `<div class="pf-bg-tile ${regionCls}${got ? ' is-on' : ''}" style="--bg-col:${b.color}" title="${ctx.esc(b.name)} Badge · ${ctx.esc(b.leader)}">` +
        `<div class="pf-bg-gem">${got ? '★' : '◇'}</div>` +
        `<div class="pf-bg-nm">${ctx.esc(b.name)}</div>` +
        `<div class="pf-bg-ldr">${ctx.esc(b.leader)}</div></div>`;
    };
    const uCount = UNOVA_BADGES.filter((b) => Boolean(uMask & (1 << b.bit)) || Boolean(ctx.TRK['boss:' + b.slug])).length;
    const jCount = JOHTO_BADGES.filter((b) => Boolean(jMask & (1 << b.bit)) || Boolean(ctx.TRK['boss:' + b.slug])).length;

    // 2. Smart Special & Battle Forms Checklist
    const hasRotom = caught.has(479);
    const hasArceus = caught.has(493);
    const hasSilvally = caught.has(773);
    const hasZygarde = caught.has(718);
    const platesOwned = ARCEUS_PLATES.filter((n) => itemNames.has(n.toLowerCase()));
    const memsOwned = SILVALLY_MEMORIES.filter((n) => itemNames.has(n.toLowerCase()));
    const megaEntries = Object.entries(ctx.PF_DATA.megaStones || {}) as Array<[string, [number, number, number, string]]>;
    let megaDone = 0;
    let megaTotal = 0;
    let gmaxDone = 0;
    let gmaxTotal = 0;
    const ownedIdSet = new Set<number>(PF.ownedItemIds || []);
    for (const [iidStr, [spId, , isGmax]] of megaEntries) {
      const iid = Number(iidStr);
      const hasStone = ownedIdSet.has(iid);
      const hasBase = caught.has(spId);
      if (isGmax) {
        gmaxTotal++;
        if (hasStone && hasBase) gmaxDone++;
      } else {
        megaTotal++;
        if (hasStone && hasBase) megaDone++;
      }
    }

    const specialFormCards = [
      {
        title: 'Rotom Appliances (5)',
        done: hasRotom ? 5 : 0,
        tot: 5,
        hint: hasRotom ? 'Interchangeable forms · Rotom obtained' : 'Base Pokémon (Rotom #479) not obtained',
      },
      {
        title: 'Arceus Plates (17)',
        done: hasArceus ? platesOwned.length : 0,
        tot: 17,
        hint: !hasSaveBag ? 'Import a save to verify Bag plates' : !hasArceus ? `Arceus not obtained (${platesOwned.length}/17 plates in bag)` : `Arceus + ${platesOwned.length}/17 Plates in bag`,
      },
      {
        title: 'Silvally Memories (17)',
        done: hasSilvally ? memsOwned.length : 0,
        tot: 17,
        hint: !hasSaveBag ? 'Import a save to verify Bag memories' : !hasSilvally ? `Silvally not obtained (${memsOwned.length}/17 memories in bag)` : `Silvally + ${memsOwned.length}/17 Memories in bag`,
      },
      {
        title: `Mega Evolution Forms (${megaTotal})`,
        done: megaDone,
        tot: megaTotal || 1,
        hint: !hasSaveBag ? 'Import a save to cross-check Mega Stones + base species' : `${megaDone}/${megaTotal} with both base Pokémon & Mega Stone`,
      },
      {
        title: `G-Max Battle Gems (${gmaxTotal})`,
        done: gmaxDone,
        tot: gmaxTotal || 1,
        hint: !hasSaveBag ? 'Import a save to cross-check G-Max Stones + base species' : `${gmaxDone}/${gmaxTotal} with both base Pokémon & G-Max Stone`,
      },
      {
        title: 'Zygarde Complete (1)',
        done: hasZygarde ? 1 : 0,
        tot: 1,
        hint: hasZygarde ? 'Battle form unlocked · Zygarde obtained' : 'Base Pokémon (Zygarde #718) not obtained',
      },
    ];

    // 3. Per-Gen Interactive Pokédex Grid
    const genRow = GEN_RANGES.find((g) => g[0] === dashGen) || GEN_RANGES[0];
    const genMons: Array<{ d: number; p: any; isCaught: boolean; isShiny: boolean; isProv: boolean }> = [];
    for (let d = genRow[2]; d <= genRow[3]; d++) {
      const forms = ctx.DEX_BY_DEXNUM[d];
      const p = forms?.[0];
      if (!p) continue;
      const isCaught = caught.has(d);
      const isShiny = shinies.has(d);
      const isProv = provShinies.has(d);
      if (dashFilter === 'caught' && !isCaught) continue;
      if (dashFilter === 'missing' && isCaught) continue;
      if (dashFilter === 'shiny' && !isShiny && !isProv) continue;
      genMons.push({ d, p, isCaught, isShiny, isProv });
    }

    const genTabsHtml = GEN_RANGES.map(([num, lbl, lo, hi]) => {
      let gGot = 0;
      for (let d = lo; d <= hi; d++) if (caught.has(d)) gGot++;
      const gTot = hi - lo + 1;
      return `<button type="button" class="pf-gen-btn${dashGen === num ? ' active' : ''}" onclick="pfDashSetGen(${num})">` +
        `<span>G${num}</span><small>${gGot}/${gTot}</small></button>`;
    }).join('');

    const livingPct = ((living.size / 1025) * 100).toFixed(1);
    const dexPct = ((caught.size / 1025) * 100).toFixed(1);

    // 4. Live "Next Story Objective" Tracker + Edge-Case Progress Pills (Rematch, Shadow Triad, School)
    const flagSet = new Set<number>(PF.activeFlags || []);
    const workVars = PF.workVars || {};
    const rematchDone = Boolean(PF.rematchStatus?.rematchComplete);
    const shadowWins = Number(PF.shadowTracker?.candidates || (flagSet.has(0x052b) ? 3 : 0));
    const schoolDone = Boolean(PF.schoolComplete || flagSet.has(0x3090));
    const storyProg = evaluateNextStoryObjective({
      unovaBadgeMask: uMask,
      johtoBadgeMask: jMask,
      firstLeague: Boolean(PF.firstLeague),
      johtoLeague: Boolean(PF.johtoLeague),
      activeFlags: flagSet,
      workVars,
      rematchComplete: rematchDone,
    });
    const nextObj = storyProg.current;
    const storyCardHtml =
      `<div class="pf-card pf-dash-card pf-story-card">` +
        `<div class="pf-card-hdr pf-tool-hdr">` +
          `<h3><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-compass"/></svg> Next Story Objective <span class="pf-pill">${storyProg.completed}/${storyProg.total} Arcs</span></h3>` +
          `<div class="pf-row">` +
            `<span class="pf-pill${schoolDone ? ' is-ok' : ''}">School: ${schoolDone ? '✓' : '—'}</span>` +
            `<span class="pf-pill${shadowWins >= 3 ? ' is-ok' : shadowWins > 0 ? ' is-warn' : ''}">Shadow Triad: ${shadowWins}/3</span>` +
            `<span class="pf-pill${rematchDone ? ' is-ok' : ''}">Rematch: ${rematchDone ? '✓ Cleared' : (PF.hallCount != null ? `HoF ×${PF.hallCount}` : '—')}</span>` +
          `</div>` +
        `</div>` +
        (nextObj
          ? `<div class="pf-story-now">` +
              `<div class="pf-story-copy">` +
                `<div class="pf-story-arc">${ctx.esc(nextObj.region)} · ${ctx.esc(nextObj.arc)}</div>` +
                `<b>${ctx.esc(nextObj.title)}</b>` +
                `<p>${ctx.esc(nextObj.guidance)}</p>` +
              `</div>` +
              `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="jumpToGuideAnchor('${ctx.esc(nextObj.anchor)}')">Open Chapter →</button>` +
            `</div>` +
            (storyProg.upcoming.length
              ? `<div class="pf-story-up"><span>Up next:</span> ${storyProg.upcoming.map((u) => `<button type="button" class="pf-story-chip" onclick="jumpToGuideAnchor('${ctx.esc(u.anchor)}')">${ctx.esc(u.arc)}</button>`).join('')}</div>`
              : '')
          : `<div class="pf-story-now"><b><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-trophy"/></svg> All 21 Major Unova, Postgame &amp; Johto Story Arcs Complete!</b></div>`) +
      `</div>`;

    root.innerHTML =
      storyCardHtml +
      // KPI Meters Strip
      `<div class="pf-dash-kpis">` +
        `<div class="pf-dash-kpi"><span>National Dex Caught</span><b>${caught.size.toLocaleString()} / 1,025</b><small>${dexPct}% · ${seen.size.toLocaleString()} seen</small><div class="pf-meter"><i style="width:${dexPct}%"></i></div></div>` +
        `<div class="pf-dash-kpi"><span>${ctx.esc(t('pf.livingDex'))}</span><b>${living.size.toLocaleString()} / 1,025</b><small>${livingPct}% physically in Party + PC</small><div class="pf-meter is-em"><i style="width:${livingPct}%"></i></div></div>` +
        `<div class="pf-dash-kpi"><span>Shiny Dex</span><b>${shinies.size.toLocaleString()}</b><small>${provShinies.size > 0 ? `${provShinies.size} provisional (pending save sync)` : 'Verified from Party & PC'}</small></div>` +
        `<div class="pf-dash-kpi"><span>${ctx.esc(t('pf.badges'))}</span><b>${uCount + jCount} / 16</b><small>${uCount}/8 Unova · ${jCount}/8 Johto</small></div>` +
      `</div>` +

      // 16-Badge Shelf Card
      `<div class="pf-card pf-dash-card">` +
        `<div class="pf-card-hdr pf-tool-hdr"><h3><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-badge"/></svg> ${ctx.esc(t('pf.badges'))}</h3><span class="pf-pill">${uCount + jCount} / 16 Earned</span></div>` +
        `<div class="pf-bg-sec-lbl">Unova League (${uCount}/8)</div>` +
        `<div class="pf-bg-grid">${UNOVA_BADGES.map((b) => badgeTile(b, uMask, 'is-u')).join('')}</div>` +
        `<div class="pf-bg-sec-lbl" style="margin-top:8px">Johto League (${jCount}/8)</div>` +
        `<div class="pf-bg-grid">${JOHTO_BADGES.map((b) => badgeTile(b, jMask, 'is-j')).join('')}</div>` +
      `</div>` +

      // Smart Special & Battle Forms Checklist
      `<div class="pf-card pf-dash-card">` +
        `<div class="pf-card-hdr pf-tool-hdr"><h3><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-sparkle"/></svg> ${ctx.esc(t('pf.specialForms'))}</h3><span class="pf-pill">${hasSaveBag ? 'Bag + Species Verified' : 'Import Save for Bag Verification'}</span></div>` +
        `<div class="pf-sf-grid">${specialFormCards.map((c) => {
          const pct = Math.min(100, Math.round((c.done / Math.max(1, c.tot)) * 100));
          return `<div class="pf-sf-tile${pct === 100 ? ' is-done' : ''}">` +
            `<div class="pf-sf-top"><b>${ctx.esc(c.title)}</b><span>${c.done}/${c.tot}</span></div>` +
            `<div class="pf-meter"><i style="width:${pct}%"></i></div>` +
            `<div class="pf-sf-hint">${ctx.esc(c.hint)}</div></div>`;
        }).join('')}</div>` +
      `</div>` +

      // Per-Generation Interactive National Dex Grid
      `<div class="pf-card pf-dash-card">` +
        `<div class="pf-card-hdr pf-tool-hdr">` +
          `<h3><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-book"/></svg> ${ctx.esc(t('pf.dexByGen'))} — ${ctx.esc(genRow[1])}</h3>` +
          `<div class="pf-seg-ctrl pf-gen-filts" role="tablist">` +
            (['all', 'caught', 'missing', 'shiny'] as const).map((f) =>
              `<button type="button" class="pf-seg-btn${dashFilter === f ? ' active' : ''}" onclick="pfDashSetFilter('${f}')">${f[0].toUpperCase() + f.slice(1)}</button>`
            ).join('') +
          `</div>` +
        `</div>` +
        `<div class="pf-gen-bar">${genTabsHtml}</div>` +
        `<div class="pf-gendex-grid">${
          genMons.length
            ? genMons.map(({ d, p, isCaught, isShiny, isProv }) => {
                const spr = (isShiny || isProv ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '';
                return `<button type="button" class="pf-gd-cell${isCaught ? ' is-got' : ''}${isShiny ? ' is-sh' : ''}${isProv ? ' is-prov' : ''}" onclick="openDexModal(${p.i})" title="#${String(d).padStart(3, '0')} ${ctx.esc(p.n)}${isProv ? ' — Pending save verification' : ''}">` +
                  `<img src="${spr}" alt="${ctx.esc(p.n)}" loading="lazy" width="34" height="34" />` +
                  `<span>#${String(d).padStart(3, '0')}</span>` +
                  `${isShiny || isProv ? `<i class="pf-gd-star">${isProv ? '✦?' : '✦'}</i>` : ''}` +
                `</button>`;
              }).join('')
            : `<div class="pf-muted" style="grid-column:1/-1;padding:12px">No Pokémon match this filter in ${ctx.esc(genRow[1])}.</div>`
        }</div>` +
      `</div>`;
  }

  w.pfDashSetGen = (g: number) => { dashGen = g; renderDashboard(); };
  w.pfDashSetFilter = (f: 'all' | 'caught' | 'missing' | 'shiny') => { dashFilter = f; renderDashboard(); };

  // =========================================================================
  // 2. REAL .SAV LIVING DEX ORGANIZER & EXPORTER (inside PC Boxes tab)
  // =========================================================================
  let ldSourceBytes: Uint8Array | null = null;
  let ldSourceName = '';
  let ldPlan: LivingDexPlan | null = null;
  let ldPreviewBox = 0;

  function permanentRegionalFormsList(): Array<{ natDex: number; form: number }> {
    const out: Array<{ natDex: number; form: number }> = [];
    for (const p of ctx.DEX) {
      if (p.f > 0 && !p.m && /(Alolan|Galarian|Hisuian|Paldean)/i.test(p.n || '')) {
        out.push({ natDex: Number(p.d), form: Number(p.f) });
      }
    }
    return out;
  }

  function renderLivingDexPanel() {
    const root = document.getElementById('pf-livingdex-root');
    if (!root) return;
    const importedBytes = ctx.getLastSaveBytes();
    const activeBytes = ldSourceBytes || importedBytes;
    const activeName = ldSourceBytes ? ldSourceName : ctx.getLastSaveName();

    let bodyHtml = '';
    if (!activeBytes) {
      bodyHtml = `<div class="pf-muted">Import a 1 MiB Boundless Black 2 save (<code>.sav</code> / <code>.dsv</code> / <code>.srm</code>) or select a fresh save file above to analyze and organize your 40 PC Boxes into a National Living Dex.</div>`;
    } else if (!ldPlan) {
      bodyHtml =
        `<div class="pf-ld-ready">` +
          `<div class="pf-muted">Ready save: <b>${ctx.esc(activeName || 'imported.sav')}</b> (${(activeBytes.length / 1024).toFixed(0)} KiB). Sorting works on an in-memory copy — your original file is never modified, and your Party stays untouched.</div>` +
          `<label class="pf-ld-chk"><input type="checkbox" id="pf-ld-confirm" /> I saved in-game, closed my emulator/3DS, and verified this file is up to date.</label>` +
          `<div class="pf-row"><button type="button" class="pf-btn pf-emerald" onclick="pfLivingDexAnalyze()">${ctx.esc(t('ld.analyze'))}</button></div>` +
        `</div>`;
    } else {
      const box = ldPlan.boxes[ldPreviewBox] || ldPlan.boxes[0];
      const boxOpts = ldPlan.boxes.map((b) => {
        const occ = b.slots.filter((s) => !s.empty).length;
        return `<option value="${b.boxIndex}"${b.boxIndex === ldPreviewBox ? ' selected' : ''}>Box ${b.boxIndex + 1}: ${ctx.esc(b.name)} (${occ}/30)</option>`;
      }).join('');

      const slotsHtml = box.slots.map((s) => {
        if (s.empty) return `<div class="pf-ld-slot is-empty">·</div>`;
        if (s.isEgg) return `<div class="pf-ld-slot is-egg" title="Egg">🥚</div>`;
        const p = ctx.dexLookup(s.species || 1, s.form || 0);
        const spr = p ? ((s.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '') : '';
        return `<div class="pf-ld-slot${s.shiny ? ' is-sh' : ''}${s.overflow ? ' is-ovf' : ''}" title="#${s.species} ${ctx.esc(p?.n || '')}${s.overflow ? ' (Overflow)' : ''}">` +
          `<img src="${spr}" alt="" width="30" height="30" />` +
          `<span>${s.species}</span></div>`;
      }).join('');

      bodyHtml =
        `<div class="pf-ld-kpis">` +
          `<div><span>Total in PC</span><b>${ldPlan.totalMonsAndEggs}</b></div>` +
          `<div><span>Unique Living Dex</span><b>${ldPlan.uniqueLivingCount} / ${ldPlan.livingTargetSlots}</b></div>` +
          `<div><span>Missing</span><b>${ldPlan.missingLivingCount}</b></div>` +
          `<div><span>Shinies Placed</span><b>${ldPlan.shinyLivingCount}</b></div>` +
          `<div><span>Duplicates &amp; Eggs</span><b>${ldPlan.extrasCount}</b></div>` +
          `<div><span>Moved</span><b>${ldPlan.movedCount}</b></div>` +
        `</div>` +
        (ldPlan.overflowCount > 0
          ? `<div class="pf-ld-warn">⚠ ${ldPlan.overflowCount} extra Pokémon/eggs will temporarily sit in empty Living Dex slots from the end (nothing is lost).</div>`
          : '') +
        `<div class="pf-row" style="margin:10px 0 8px">` +
          `<select class="pf-select" onchange="pfLivingDexSelectBox(Number(this.value))">${boxOpts}</select>` +
          `<button type="button" class="pf-btn" onclick="pfLivingDexDownloadBackup()">⬇ ${ctx.esc(t('ld.backup'))}</button>` +
          `<button type="button" class="pf-btn pf-emerald" onclick="pfLivingDexExport()">⬇ ${ctx.esc(t('ld.export'))}</button>` +
        `</div>` +
        `<div class="pf-ld-box-grid">${slotsHtml}</div>`;
    }

    root.innerHTML =
      `<details class="pf-ld-collapse"${ldPlan ? ' open' : ''}>` +
        `<summary class="pf-ld-sum">` +
          `<div class="pf-ld-sum-l"><b>${ctx.esc(t('ld.title'))}</b><span class="pf-muted">90-block CRC16 verified · 1 slot/species + regional forms · Party untouched</span></div>` +
          `<span class="pf-pill">${ldPlan ? `${ldPlan.uniqueLivingCount}/${ldPlan.livingTargetSlots} Planned` : (activeBytes ? 'Save Ready' : 'Expand ▾')}</span>` +
        `</summary>` +
        `<div class="pf-ld-body">` +
          `<div class="pf-row" style="justify-content:flex-end;margin-bottom:8px"><label class="pf-btn pf-btn-sm" style="cursor:pointer">Choose Fresh Save…<input type="file" accept=".sav,.dsv,.srm" hidden onchange="pfLivingDexPickFile(this)" /></label></div>` +
          bodyHtml +
        `</div>` +
      `</details>`;
  }

  w.pfLivingDexPickFile = async (input: HTMLInputElement) => {
    const f = input.files?.[0];
    if (!f) return;
    ldSourceBytes = new Uint8Array(await f.arrayBuffer());
    ldSourceName = f.name;
    ldPlan = null;
    renderLivingDexPanel();
  };

  w.pfLivingDexAnalyze = () => {
    const chk = document.getElementById('pf-ld-confirm') as HTMLInputElement | null;
    if (chk && !chk.checked) {
      ctx.pfToast('Please check the confirmation box first (ensure your emulator is closed).', 'err');
      return;
    }
    const bytes = ldSourceBytes || ctx.getLastSaveBytes();
    if (!bytes) return;
    try {
      ldPlan = planLivingDexSort(bytes, ctx.normSid, permanentRegionalFormsList());
      ldPreviewBox = 0;
      renderLivingDexPanel();
      ctx.pfToast(`Living Dex plan ready: ${ldPlan.uniqueLivingCount} unique entries, ${ldPlan.movedCount} moved (90/90 CRC blocks valid).`, 'ok');
    } catch (err: any) {
      ctx.pfToast(err?.message || 'Living Dex analysis failed.', 'err');
    }
  };

  w.pfLivingDexSelectBox = (bi: number) => { ldPreviewBox = bi; renderLivingDexPanel(); };

  function downloadUint8(bytes: Uint8Array, filename: string) {
    const blob = new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  w.pfLivingDexDownloadBackup = () => {
    const bytes = ldSourceBytes || ctx.getLastSaveBytes();
    if (!bytes) return;
    const baseName = (ldSourceBytes ? ldSourceName : ctx.getLastSaveName()) || 'bb2-save.sav';
    downloadUint8(bytes, baseName.replace(/(\.[^.]+)$/, '-backup$1'));
  };

  w.pfLivingDexExport = () => {
    const bytes = ldSourceBytes || ctx.getLastSaveBytes();
    if (!bytes || !ldPlan) return;
    try {
      const sorted = exportLivingDexSave(bytes, ldPlan);
      const baseName = (ldSourceBytes ? ldSourceName : ctx.getLastSaveName()) || 'bb2-save.sav';
      const outName = /\.(sav|dsv|srm)$/i.test(baseName)
        ? baseName.replace(/(\.[^.]+)$/, '-living-dex$1')
        : `${baseName}-living-dex.sav`;
      downloadUint8(sorted, outName);
      ctx.pfToast(`Exported verified Living Dex save: ${outName}`, 'ok');
    } catch (err: any) {
      ctx.pfToast(err?.message || 'Living Dex export aborted.', 'err');
    }
  };

  // =========================================================================
  // 3. BATTLE FACILITY -> DAMAGE CALC & GEN 5 SWITCH-IN AI BRIDGE
  // =========================================================================
  const defaultMonMoves = (p: any): number[] => {
    if (!p) return [33];
    const mvs = (p.ls || []).map((x: any) => x[1]).filter((mid: number) => ctx.MOVES[mid] && ctx.MOVES[mid][3] > 0).slice(-4);
    return mvs.length ? mvs : [33];
  };

  function loadFacilityTrainerIntoCalc(venueId: string, trainerId: string) {
    const loadFrom = (fac: any) => {
      const v = fac?.venues?.find((x: any) => x.id === venueId);
      const tr = v?.trainers?.find((x: any) => x.id === trainerId);
      if (!tr) return;
      const slots = (tr.mons || []).map((m: FacilityMon) => {
        const p = ctx.DEX_BY_I[m.i] || ctx.dexLookup(m.sp, m.fm) || ctx.DEX[0];
        const natIdx = Math.max(0, NATURE_LIST.indexOf(m.nat || 'Hardy'));
        const ivVal = m.iv ?? 31;
        return {
          pidx: p.i,
          name: p.n,
          lv: m.lv || 50,
          nat: natIdx,
          ability: p.ab?.[0] || '',
          item: m.it || '',
          ivs: [ivVal, ivVal, ivVal, ivVal, ivVal, ivVal],
          evs: m.ev?.length === 6 ? m.ev.slice(0, 6) : [0, 0, 0, 0, 0, 0],
          moves: m.mvs?.length ? m.mvs : defaultMonMoves(p),
          fainted: false,
        };
      });
      if (typeof w.setGuideView === 'function') w.setGuideView('profile');
      if (typeof w.setProfileTab === 'function') w.setProfileTab('calc');
      ctx.onLoadEnemyTeam?.(`${v.name}: ${tr.name}`, slots);
    };
    const existing = getFacilitiesSync();
    if (existing) loadFrom(existing);
    else ensureFacilitiesLoaded().then(loadFrom).catch(() => {});
  }

  // =========================================================================
  // 4. SHINY HUNT PRO: GAMEPAD BINDING, CUSTOM KEYBIND, MULTI-HUNT PARKING
  // =========================================================================
  interface ShinyProState {
    keyCode: string;
    keyLabel: string;
    padBtn: number | null;
    paused: Array<{ pidx: number; name: string; count: number; updatedAt: string }>;
  }
  const shPro: ShinyProState = { keyCode: '', keyLabel: '', padBtn: null, paused: [] };
  try {
    const raw = localStorage.getItem(SH_PRO_KEY);
    if (raw) Object.assign(shPro, JSON.parse(raw));
  } catch {}
  const saveShPro = () => { try { localStorage.setItem(SH_PRO_KEY, JSON.stringify(shPro)); } catch {} };

  let shCaptureMode: '' | 'key' | 'pad' = '';
  let padRaf = 0;
  const prevPadButtons = new Map<string, boolean[]>();

  function pollGamepads() {
    padRaf = 0;
    const isShinyOpen = document.documentElement.dataset.view === 'profile' &&
      !!document.querySelector('.pf-pane[data-pfpane="shiny"].active');
    if (!isShinyOpen && shCaptureMode !== 'pad') return;

    const pads = typeof navigator.getGamepads === 'function' ? Array.from(navigator.getGamepads()).filter(Boolean) : [];
    const statusEl = document.getElementById('sh-pad-status');
    if (statusEl) {
      statusEl.textContent = pads.length ? `🎮 Controller connected (${pads[0]!.id.slice(0, 28)})` : 'No controller detected — press any button';
    }
    for (const pad of pads) {
      if (!pad) continue;
      const pk = `${pad.index}|${pad.id}`;
      const now = Array.from(pad.buttons, (b) => b.pressed || b.value >= 0.65);
      const prev = prevPadButtons.get(pk) || now.map(() => false);
      for (let bi = 0; bi < now.length; bi++) {
        if (now[bi] && !prev[bi]) {
          if (shCaptureMode === 'pad') {
            shPro.padBtn = bi;
            shCaptureMode = '';
            saveShPro();
            renderShinyPro();
            ctx.pfToast(`Bound controller Button ${bi} to +1 Encounter`, 'ok');
          } else if (shPro.padBtn === bi) {
            ctx.shStep(1);
          }
        }
      }
      prevPadButtons.set(pk, now);
    }
    padRaf = requestAnimationFrame(pollGamepads);
  }

  function startPadLoop() {
    if (!padRaf) padRaf = requestAnimationFrame(pollGamepads);
  }

  // Park current hunt automatically when switching target if count > 0
  const origSelectTarget = w.shSelectTarget;
  w.shSelectTarget = (nextVal: any) => {
    const SH = ctx.getSH();
    const nextPidx = Number(nextVal);
    if (SH.targetPidx !== nextPidx && SH.count > 0) {
      const curMon = ctx.DEX_BY_I[SH.targetPidx];
      shPro.paused = shPro.paused.filter((x) => x.pidx !== SH.targetPidx);
      shPro.paused.unshift({
        pidx: SH.targetPidx,
        name: curMon?.n || `Pokémon #${SH.targetPidx}`,
        count: SH.count,
        updatedAt: new Date().toLocaleDateString(),
      });
      shPro.paused = shPro.paused.slice(0, 20);
      saveShPro();
      SH.count = 0;
    }
    // Check if next target was paused — resume it automatically!
    const existing = shPro.paused.find((x) => x.pidx === nextPidx);
    if (existing) {
      SH.count = existing.count;
      shPro.paused = shPro.paused.filter((x) => x.pidx !== nextPidx);
      saveShPro();
    }
    if (typeof origSelectTarget === 'function') origSelectTarget(nextPidx);
    renderShinyPro();
  };

  // Preserve speciesId on completed shiny hunt entries for provisional reconciliation
  const origMarkCaught = w.shMarkCaught;
  w.shMarkCaught = () => {
    const SH = ctx.getSH();
    const p = ctx.DEX_BY_I[SH.targetPidx];
    if (typeof origMarkCaught === 'function') origMarkCaught();
    if (p && SH.history?.[0] && !SH.history[0].speciesId) {
      SH.history[0].speciesId = p.d;
      ctx.saveSH();
    }
    renderDashboard();
  };

  document.addEventListener('keydown', (e) => {
    if (shCaptureMode === 'key') {
      e.preventDefault();
      e.stopPropagation();
      shPro.keyCode = e.code;
      shPro.keyLabel = e.key === ' ' ? 'Space' : e.key.length === 1 ? e.key.toUpperCase() : e.code;
      shCaptureMode = '';
      saveShPro();
      renderShinyPro();
      ctx.pfToast(`Bound ${shPro.keyLabel} to +1 Encounter`, 'ok');
      return;
    }
    if (!shPro.keyCode || e.code !== shPro.keyCode) return;
    if (document.documentElement.dataset.view !== 'profile') return;
    if (!document.querySelector('.pf-pane[data-pfpane="shiny"].active')) return;
    if (e.target && /^(INPUT|SELECT|TEXTAREA)$/.test((e.target as HTMLElement).tagName)) return;
    e.preventDefault();
    ctx.shStep(1);
  });

  function renderShinyPro() {
    const root = document.getElementById('sh-pro-root');
    if (!root) return;
    startPadLoop();
    root.innerHTML =
      `<div class="sh-binds-bar">` +
        `<div class="sh-bind-grp">` +
          `<span><svg class="ui-ic" aria-hidden="true"><use href="#ic-sliders"/></svg> ${ctx.esc(t('sh.hotkey'))}:</span>` +
          `<button type="button" class="pf-btn pf-btn-sm${shCaptureMode === 'key' ? ' pf-emerald' : ''}" onclick="shStartBind('key')">${shCaptureMode === 'key' ? 'Press a key…' : ctx.esc(shPro.keyLabel || 'Bind Key')}</button>` +
          (shPro.keyCode ? `<button type="button" class="pf-btn pf-btn-sm" onclick="shClearBind('key')">×</button>` : '') +
        `</div>` +
        `<div class="sh-bind-grp">` +
          `<span><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-gamepad"/></svg> ${ctx.esc(t('sh.gamepad'))}:</span>` +
          `<button type="button" class="pf-btn pf-btn-sm${shCaptureMode === 'pad' ? ' pf-emerald' : ''}" onclick="shStartBind('pad')">${shCaptureMode === 'pad' ? 'Press button…' : shPro.padBtn != null ? 'Button ' + shPro.padBtn : 'Bind Button'}</button>` +
          (shPro.padBtn != null ? `<button type="button" class="pf-btn pf-btn-sm" onclick="shClearBind('pad')">×</button>` : '') +
          `<small class="pf-muted" id="sh-pad-status"></small>` +
        `</div>` +
      `</div>` +
      `<div class="sh-paused-sec">` +
        `<h4 class="sh-log-hdr">${ctx.esc(t('sh.pausedHunts'))} (${shPro.paused.length})</h4>` +
        (shPro.paused.length
          ? `<div class="pf-journal-list">${shPro.paused.map((h) =>
              `<div class="pf-journal-item"><span><b>${ctx.esc(h.name)}</b> — ${h.count.toLocaleString()} encounters <small class="pf-muted">(${ctx.esc(h.updatedAt)})</small></span>` +
              `<span class="pf-row"><button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="shResumePaused(${h.pidx})">Resume</button>` +
              `<button type="button" class="pf-btn pf-btn-sm" onclick="shDropPaused(${h.pidx})">×</button></span></div>`
            ).join('')}</div>`
          : `<div class="pf-muted" style="font-size:11.5px">Switching targets automatically parks any active hunt here so you never lose progress.</div>`) +
      `</div>`;
  }

  w.shStartBind = (kind: 'key' | 'pad') => {
    shCaptureMode = shCaptureMode === kind ? '' : kind;
    renderShinyPro();
    if (kind === 'pad') startPadLoop();
  };
  w.shClearBind = (kind: 'key' | 'pad') => {
    if (kind === 'key') { shPro.keyCode = ''; shPro.keyLabel = ''; }
    else { shPro.padBtn = null; }
    saveShPro();
    renderShinyPro();
  };
  w.shResumePaused = (pidx: number) => {
    const sel = document.getElementById('sh-target-sel') as HTMLSelectElement | null;
    if (sel) sel.value = String(pidx);
    w.shSelectTarget(pidx);
  };
  w.shDropPaused = (pidx: number) => {
    shPro.paused = shPro.paused.filter((x) => x.pidx !== pidx);
    saveShPro();
    renderShinyPro();
  };

  // =========================================================================
  // 5. TRANSPARENT OBS OVERLAY URL GENERATOR (overlay.html#...)
  // =========================================================================
  function buildObsOverlayUrl(): string {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const team = ctx.getActiveParty().slice(0, 6).map((m) => {
      const p = ctx.dexLookup(m.species, m.form);
      const hp = m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100;
      return {
        n: m.nickname || p?.n || `#${m.species}`,
        lv: m.level || 50,
        sh: !!m.shiny,
        hp,
        spr: p ? ((m.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '') : '',
      };
    });
    const payload = {
      tr: PF.trainer || 'Redux Trainer',
      dex: caught.size,
      ub: Number(PF.unovaBadgeMask || 0),
      jb: Number(PF.johtoBadgeMask || 0),
      team,
    };
    const bytes = new TextEncoder().encode(JSON.stringify(payload));
    let bin = '';
    bytes.forEach((b) => { bin += String.fromCharCode(b); });
    const b64 = btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    const base = new URL('./overlay.html', location.href).href;
    return `${base}#${b64}`;
  }

  w.pfOpenObsOverlay = () => {
    const url = buildObsOverlayUrl();
    window.open(url, 'bb2_obs_overlay', 'width=860,height=220');
  };
  w.pfCopyObsOverlayUrl = async () => {
    const url = buildObsOverlayUrl();
    try {
      await navigator.clipboard.writeText(url);
      ctx.pfToast('Copied transparent OBS Browser Source URL to clipboard!', 'ok');
    } catch {
      prompt('Copy transparent OBS Browser Source URL:', url);
    }
  };

  // =========================================================================
  // 6. SHAREABLE TRAINER CARD PNG WITH FAVORITE SHINIES (UP TO 12) + PRIVACY TOGGLE
  // =========================================================================
  let favShinies: string[] = []; // array of `${species}-${form}`
  try {
    const raw = localStorage.getItem(FAV_SHINIES_KEY);
    if (raw) favShinies = JSON.parse(raw);
  } catch {}
  let shareShowName = true;
  let shareShowId = false;

  function ownedShinyPool(): Array<{ key: string; species: number; form: number; name: string; spr: string }> {
    const PF = ctx.getPF();
    const seen = new Set<string>();
    const out: Array<{ key: string; species: number; form: number; name: string; spr: string }> = [];
    const pushMon = (m: any) => {
      if (!m || m.egg || !m.shiny) return;
      const k = `${m.species}-${m.form || 0}`;
      if (seen.has(k)) return;
      seen.add(k);
      const p = ctx.dexLookup(m.species, m.form || 0);
      if (!p) return;
      out.push({ key: k, species: m.species, form: m.form || 0, name: p.n, spr: ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] || '' });
    };
    for (const m of (PF.party || [])) pushMon(m);
    for (const bi of Object.keys(PF.boxes || {})) {
      for (const m of (PF.boxes[bi]?.mons || [])) pushMon(m);
    }
    return out;
  }

  function renderShareCardModal() {
    const body = document.getElementById('pf-share-body');
    if (!body) return;
    const pool = ownedShinyPool();
    body.innerHTML =
      `<div class="pf-row" style="margin-bottom:10px">` +
        `<label class="pf-chip-toggle"><input type="checkbox" ${shareShowName ? 'checked' : ''} onchange="pfShareOpt('name',this.checked)" /> Show Trainer Name</label>` +
        `<label class="pf-chip-toggle"><input type="checkbox" ${shareShowId ? 'checked' : ''} onchange="pfShareOpt('id',this.checked)" /> Show Trainer ID</label>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="pfShareClearFavs()">Clear Shinies</button>` +
      `</div>` +
      `<div class="pf-muted" style="font-size:11.5px;margin-bottom:8px">${ctx.esc(t('pf.favShinies'))}: <b>${favShinies.length}/12</b> selected (click to toggle, order preserved)</div>` +
      (pool.length
        ? `<div class="pf-fav-grid">${pool.map((s) => {
            const idx = favShinies.indexOf(s.key);
            return `<button type="button" class="pf-fav-tile${idx >= 0 ? ' active' : ''}" onclick="pfShareToggleFav('${s.key}')">` +
              `<img src="${s.spr}" width="44" height="44" alt="" />` +
              `<span>${ctx.esc(s.name)}</span>` +
              (idx >= 0 ? `<i>${idx + 1}</i>` : '') +
            `</button>`;
          }).join('')}</div>`
        : `<div class="pf-muted" style="font-size:11.5px;padding:8px 0">No shiny Pokémon found in your imported Party or PC Boxes yet — your card will still include your 6-slot Team, Badges, and Pokédex stats.</div>`) +
      `<div class="pf-row" style="margin-top:12px;justify-content:flex-end">` +
        `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="pfDownloadEnhancedCardPng()">⬇ Download Trainer Card PNG</button>` +
      `</div>`;
  }

  w.pfExportTrainerCardPng = () => {
    const modal = document.getElementById('pf-share-modal');
    if (!modal) return w.pfDownloadEnhancedCardPng();
    modal.hidden = false;
    renderShareCardModal();
  };
  w.pfCloseShareModal = () => {
    const modal = document.getElementById('pf-share-modal');
    if (modal) modal.hidden = true;
  };
  w.pfShareOpt = (k: 'name' | 'id', val: boolean) => {
    if (k === 'name') shareShowName = val;
    else shareShowId = val;
  };
  w.pfShareClearFavs = () => {
    favShinies = [];
    try { localStorage.setItem(FAV_SHINIES_KEY, '[]'); } catch {}
    renderShareCardModal();
  };
  w.pfShareToggleFav = (key: string) => {
    const idx = favShinies.indexOf(key);
    if (idx >= 0) favShinies.splice(idx, 1);
    else if (favShinies.length < 12) favShinies.push(key);
    try { localStorage.setItem(FAV_SHINIES_KEY, JSON.stringify(favShinies)); } catch {}
    renderShareCardModal();
  };
  w.pfDownloadEnhancedCardPng = async () => {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const living = computeLivingDexSet();
    const pool = ownedShinyPool();
    const chosenShinies = favShinies.map((k) => pool.find((s) => s.key === k)).filter(Boolean) as typeof pool;
    const hasShowcase = chosenShinies.length > 0;

    const c = document.createElement('canvas');
    c.width = 960;
    c.height = hasShowcase ? 620 : 480;
    const g = c.getContext('2d')!;
    const grd = g.createLinearGradient(0, 0, c.width, c.height);
    grd.addColorStop(0, '#0f172a');
    grd.addColorStop(0.55, '#1e293b');
    grd.addColorStop(1, '#1e3a5f');
    g.fillStyle = grd;
    g.fillRect(0, 0, c.width, c.height);
    g.strokeStyle = '#38bdf8';
    g.lineWidth = 4;
    g.strokeRect(10, 10, c.width - 20, c.height - 20);

    g.fillStyle = '#fbbf24';
    g.font = 'bold 14px system-ui';
    g.fillText('POKÉMON BOUNDLESS BLACK 2 REDUX · TRAINER CARD', 34, 44);
    g.fillStyle = '#f8fafc';
    g.font = '900 34px system-ui';
    g.fillText(shareShowName ? (PF.trainer || 'Redux Trainer') : 'Boundless Trainer', 34, 88);

    const uB = UNOVA_BADGES.filter((b) => Boolean((PF.unovaBadgeMask || 0) & (1 << b.bit))).length;
    const jB = JOHTO_BADGES.filter((b) => Boolean((PF.johtoBadgeMask || 0) & (1 << b.bit))).length;
    const curDiff = (PF.difficulty || document.documentElement.dataset.diff || 'normal').toUpperCase();
    g.fillStyle = '#94a3b8';
    g.font = 'bold 16px system-ui';
    const idPart = shareShowId && PF.tid != null ? `ID: ${String(PF.tid).padStart(5, '0')}   ·   ` : '';
    g.fillText(`${idPart}MODE: ${curDiff}   ·   BADGES: ${uB + jB}/16 (${uB}U / ${jB}J)`, 34, 120);

    g.fillStyle = '#38bdf8';
    g.font = '900 20px system-ui';
    g.fillText(`Dex: ${caught.size}/1,025   ·   Living: ${living.size}/1,025   ·   Shinies: ${(PF.shinySpeciesIds || []).length}`, 34, 158);

    const loadImg = (src: string) => new Promise<HTMLImageElement | null>((res) => {
      if (!src) return res(null);
      const im = new Image();
      im.onload = () => res(im);
      im.onerror = () => res(null);
      im.src = src;
    });

    const team = ctx.getActiveParty().slice(0, 6);
    for (let i = 0; i < team.length; i++) {
      const m = team[i];
      const p = ctx.dexLookup(m.species, m.form);
      if (!p) continue;
      const x = 34 + i * 150;
      const y = 190;
      g.fillStyle = 'rgba(255,255,255,0.08)';
      g.fillRect(x, y, 138, 176);
      g.strokeStyle = m.shiny ? '#fbbf24' : 'rgba(148,163,184,0.35)';
      g.lineWidth = 1.5;
      g.strokeRect(x, y, 138, 176);
      const spr = (m.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '';
      const im = await loadImg(spr);
      if (im) { g.imageSmoothingEnabled = false; g.drawImage(im, x + 25, y + 14, 88, 88); }
      g.fillStyle = '#f8fafc';
      g.font = 'bold 14px system-ui';
      g.fillText((m.shiny ? '★ ' : '') + (m.nickname || p.n).slice(0, 13), x + 10, y + 128);
      g.fillStyle = '#94a3b8';
      g.font = '13px system-ui';
      g.fillText('Lv ' + (m.level || 50), x + 10, y + 152);
    }

    if (hasShowcase) {
      g.fillStyle = '#fbbf24';
      g.font = 'bold 14px system-ui';
      g.fillText(`✦ FAVORITE SHINIES SHOWCASE (${chosenShinies.length})`, 34, 410);
      for (let i = 0; i < chosenShinies.length; i++) {
        const s = chosenShinies[i];
        const x = 34 + i * 74;
        const y = 426;
        g.fillStyle = 'rgba(251,191,36,0.09)';
        g.fillRect(x, y, 66, 90);
        g.strokeStyle = 'rgba(251,191,36,0.4)';
        g.lineWidth = 1;
        g.strokeRect(x, y, 66, 90);
        const im = await loadImg(s.spr);
        if (im) { g.imageSmoothingEnabled = false; g.drawImage(im, x + 5, y + 6, 56, 56); }
        g.fillStyle = '#f8fafc';
        g.font = 'bold 10px system-ui';
        g.fillText(s.name.slice(0, 9), x + 5, y + 80);
      }
    }

    g.fillStyle = '#64748b';
    g.font = '12px system-ui';
    g.fillText('Generated locally by Boundless Black 2 Redux Official Strategy Guide · Zero data uploaded', 34, c.height - 26);

    const a = document.createElement('a');
    a.href = c.toDataURL('image/png');
    a.download = `bb2-trainer-card-${(shareShowName ? (PF.trainer || 'trainer') : 'trainer').replace(/[^a-z0-9_-]/gi, '')}.png`;
    a.click();
    w.pfCloseShareModal();
  };

  // =========================================================================
  // 7. DRAG-AND-DROP + KEYBOARD (ALT+LEFT/RIGHT) PROFILE TAB REORDERING
  // =========================================================================
  function initTabReordering() {
    const bar = document.querySelector<HTMLElement>('.pf-subtabs');
    if (!bar) return;
    const defaultOrder = Array.from(bar.querySelectorAll<HTMLElement>('.pf-tab-btn')).map((b) => b.dataset.pftab || '');

    const applyOrder = (order: string[]) => {
      const byKey = new Map<string, HTMLElement>();
      bar.querySelectorAll<HTMLElement>('.pf-tab-btn').forEach((b) => byKey.set(b.dataset.pftab || '', b));
      for (const k of order) {
        const el = byKey.get(k);
        if (el) { bar.appendChild(el); byKey.delete(k); }
      }
      for (const el of byKey.values()) bar.appendChild(el);
    };

    const saveOrder = () => {
      const ord = Array.from(bar.querySelectorAll<HTMLElement>('.pf-tab-btn')).map((b) => b.dataset.pftab || '');
      try { localStorage.setItem(TAB_ORDER_KEY, JSON.stringify(ord)); } catch {}
    };

    try {
      const saved = JSON.parse(localStorage.getItem(TAB_ORDER_KEY) || 'null');
      if (Array.isArray(saved) && saved.length) applyOrder(saved);
    } catch {}

    let dragged: HTMLElement | null = null;
    bar.querySelectorAll<HTMLElement>('.pf-tab-btn').forEach((btn) => {
      btn.draggable = true;
      btn.title = 'Drag to reorder · Alt + ← / → on keyboard';
      btn.addEventListener('dragstart', (e) => {
        dragged = btn;
        btn.classList.add('is-dragging');
        e.dataTransfer?.setData('text/plain', btn.dataset.pftab || '');
      });
      btn.addEventListener('dragend', () => {
        dragged = null;
        btn.classList.remove('is-dragging');
        bar.querySelectorAll('.pf-tab-btn.is-drop-over').forEach((x) => x.classList.remove('is-drop-over'));
      });
      btn.addEventListener('dragover', (e) => {
        if (!dragged || dragged === btn) return;
        e.preventDefault();
        btn.classList.add('is-drop-over');
      });
      btn.addEventListener('dragleave', () => btn.classList.remove('is-drop-over'));
      btn.addEventListener('drop', (e) => {
        e.preventDefault();
        btn.classList.remove('is-drop-over');
        if (!dragged || dragged === btn) return;
        const all = Array.from(bar.children);
        const fromIdx = all.indexOf(dragged);
        const toIdx = all.indexOf(btn);
        if (fromIdx < toIdx) bar.insertBefore(dragged, btn.nextSibling);
        else bar.insertBefore(dragged, btn);
        saveOrder();
      });
      btn.addEventListener('keydown', (e) => {
        if (!e.altKey) return;
        if (e.key === 'ArrowLeft' && btn.previousElementSibling) {
          e.preventDefault();
          bar.insertBefore(btn, btn.previousElementSibling);
          btn.focus();
          saveOrder();
        } else if (e.key === 'ArrowRight' && btn.nextElementSibling) {
          e.preventDefault();
          bar.insertBefore(btn.nextElementSibling, btn);
          btn.focus();
          saveOrder();
        }
      });
    });

    w.pfResetTabOrder = () => {
      applyOrder(defaultOrder);
      try { localStorage.removeItem(TAB_ORDER_KEY); } catch {}
      ctx.pfToast('Profile tab order reset to default.', 'ok');
    };
  }

  // =========================================================================
  // 8. BROADCAST LIVE SUMMARY TO PERSISTENT MINI-PROFILE & MINI-TEAM TOPBAR
  // =========================================================================
  function notifyTopbarSummary() {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const party = ctx.getActiveParty().slice(0, 6).map((m) => {
      const p = ctx.dexLookup(m.species, m.form);
      return {
        pidx: p?.i || 1,
        name: m.nickname || p?.n || `#${m.species}`,
        level: m.level || 50,
        shiny: !!m.shiny,
        spr: p ? ((m.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '') : '',
        hpPct: m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100,
      };
    });
    window.dispatchEvent(new CustomEvent('bb2:profile-summary', {
      detail: {
        source: PF.source || 'manual',
        trainer: PF.trainer || '',
        firstLeague: !!PF.firstLeague,
        johtoLeague: !!PF.johtoLeague,
        money: PF.money,
        playSeconds: PF.playSeconds,
        dexCaught: caught.size,
        party,
      },
    }));
  }

  // Initialize tab reordering & expose bridge
  initTabReordering();
  w.pfLoadFacilityTrainerIntoCalc = loadFacilityTrainerIntoCalc;
  applyDomI18n();

  return {
    renderDashboard,
    renderShinyPro,
    renderLivingDexPanel,
    notifyTopbarSummary,
    loadFacilityTrainerIntoCalc,
  };
}
