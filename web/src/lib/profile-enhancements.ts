/**
 * Profile Hub enhancements: badge shelf, Living Dex organizer/exporter, Gen 5 Damage Calc UI,
 * Shiny Hunt Pro controls, shareable Trainer Card PNG export, and OBS overlay URL builder.
 */
import { Option, Schema } from 'effect';
import { planLivingDexSort, exportLivingDexSave } from './living-dex';
import type { LivingDexPlan } from './living-dex';
import { ensureFacilitiesLoaded, getFacilitiesSync } from './extras-data';
import type { FacilityMon } from './extras-data';
import { evaluateNextStoryObjective, STORY_MILESTONES } from './save-flags';
import { mountPlanner } from './campaign-planner';
import { LEVEL_CAP_ROWS, activeCapIndex } from './level-caps-data';
import type { CapDifficulty } from './level-caps-data';
import { t, applyDomI18n } from './i18n';
import { closeNativeDialog, openNativeDialog } from './native-dialog';
import { isElement } from './dom-guards';
import { formatGenderBadgeHtml, formatGenderChar, normalizeMonGender } from './profile/battle-wire';
import type { DexEntry, MoveRow, TrainerMon, TrainerRec } from './types';
import '../styles/profile-enhancements.css';

const FAV_SHINIES_KEY = 'bb2_pf_fav_shinies_v1';
const SH_PRO_KEY = 'bb2_sh_pro_v1';
const OBS_LAYOUT_KEY = 'bb2_obs_layout_v1';
const ADV_PINS_KEY = 'bb2_adv_pins_v1';

type ObsLayout = 'both' | 'team' | 'badges';

type ObsDir = 'row' | 'col';

function readObsLayout(): { layout: ObsLayout; dir: ObsDir } {
  try {
    const raw = JSON.parse(localStorage.getItem(OBS_LAYOUT_KEY) || '{}');
    const layout: ObsLayout = raw.layout === 'team' || raw.layout === 'badges' ? raw.layout : 'both';
    const dir: ObsDir = raw.dir === 'col' ? 'col' : 'row';

    return { layout, dir };
  } catch {
    return { layout: 'both', dir: 'row' };
  }
}

const progressIcons = {
  pokeball: 'text-info',
  box: 'text-success',
  sparkle: 'text-violet-fg',
  badge: 'text-milestone-fg',
  swords: 'text-destructive',
  bag: 'text-teal-fg',
};

function progressCard(
  icon: keyof typeof progressIcons,
  label: string,
  count: number,
  detail: string,
  total?: number,
  destination?: 'boxes' | 'team' | 'trainers' | 'tracker',
) {
  const classes =
    'pf-dash-kpi row-span-3 grid min-w-0 grid-rows-subgrid gap-y-2 rounded-none border-0 bg-card p-4 text-left font-sans text-foreground tabular-nums';

  const action = destination === 'tracker' ? 'openTrackerModal()' : `setGuideView('profile','${destination}')`;

  const start = destination
    ? `<button type="button" onclick="${action}" class="${classes} group cursor-pointer transition-colors hover:bg-[var(--surface-elevated)]">`
    : `<div class="${classes}">`;

  return `${start}
    <span class="flex w-full items-center gap-2 text-[12px] font-bold leading-tight text-foreground">
      <span class="grid size-6 shrink-0 place-items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] ${progressIcons[icon]}">
        <svg class="size-3.5" aria-hidden="true"><use href="#ic-${icon}"/></svg>
      </span>
      <span class="truncate">${label}</span>
      ${destination ? '<span class="ml-auto icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground group-hover:text-foreground transition-colors" aria-hidden="true"></span>' : ''}
    </span>
    <span class="flex flex-wrap items-baseline gap-x-1.5 leading-none font-mono tabular-nums">
      <b class="text-[24px] font-bold tracking-tight text-foreground">${count.toLocaleString()}</b>
      ${total ? `<span class="text-[13px] font-semibold text-muted-foreground">/ ${total.toLocaleString()}</span>` : ''}
    </span>
    <span class="text-[11.5px] font-medium leading-snug text-balance text-muted-foreground">${detail}</span>
  ${destination ? '</button>' : '</div>'}`;
}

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
  'Flame Plate',
  'Splash Plate',
  'Zap Plate',
  'Meadow Plate',
  'Icicle Plate',
  'Fist Plate',
  'Toxic Plate',
  'Earth Plate',
  'Sky Plate',
  'Mind Plate',
  'Insect Plate',
  'Stone Plate',
  'Spooky Plate',
  'Draco Plate',
  'Dread Plate',
  'Iron Plate',
  'Pixie Plate',
];

const SILVALLY_MEMORIES = [
  'Fire Memory',
  'Water Memory',
  'Electric Memory',
  'Grass Memory',
  'Ice Memory',
  'Fighting Memory',
  'Poison Memory',
  'Ground Memory',
  'Flying Memory',
  'Psychic Memory',
  'Bug Memory',
  'Rock Memory',
  'Ghost Memory',
  'Dragon Memory',
  'Dark Memory',
  'Steel Memory',
  'Fairy Memory',
];

const NATURE_LIST = [
  'Hardy',
  'Lonely',
  'Brave',
  'Adamant',
  'Naughty',
  'Bold',
  'Docile',
  'Relaxed',
  'Impish',
  'Lax',
  'Timid',
  'Hasty',
  'Serious',
  'Jolly',
  'Naive',
  'Modest',
  'Mild',
  'Quiet',
  'Bashful',
  'Rash',
  'Calm',
  'Gentle',
  'Sassy',
  'Careful',
  'Quirky',
];

export interface ProfileEnhCtx {
  getPF: () => any;
  getSH: () => any;
  saveSH: () => void;
  shStep: (delta: number) => void;
  shRender: () => void;
  setShinyTargetCombo?: (pidx: number) => void;
  getLastSaveBytes: () => Uint8Array | null;
  getLastSaveName: () => string;
  getActiveParty: () => Array<any>;
  getMergedCaughtSet: () => Set<number>;
  dexLookup: (sp: number, fm: number) => any;
  normSid: (raw: number) => number;
  PF_DATA: any;
  DEX: Array<any>;
  DEX_BY_I: Record<number, DexEntry>;
  DEX_BY_DEXNUM: Record<number, Array<DexEntry>>;
  MOVES: Record<string, MoveRow>;
  TYPES: Array<string>;
  TYPE_EFF: Array<number>[];
  MON_IMG: Record<string, string>;
  getShinyImg: (s: string) => string;
  getTrainers: () => Record<string, TrainerRec>;
  getTrainerMons: () => Record<string, TrainerMon>;
  TRK: Record<string, 1>;
  esc: (s: any) => string;
  tpill: (ti: number) => string;
  openDexModal: (i: number) => void;
  pfToast: (msg: string, kind?: string) => void;
  onLoadEnemyTeam?: (
    label: string,
    slots: Array<{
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
    }>,
  ) => void;
}

function downloadUint8(bytes: Uint8Array, filename: string) {
  const blob = new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, 1000);
}

function connectedPads() {
  try {
    return typeof navigator.getGamepads === 'function' ? [...navigator.getGamepads()].filter(Boolean) : [];
  } catch {
    // Embedded guides may be denied gamepad access by Permissions Policy.
    return [];
  }
}

function controllerStatus(pad: Gamepad | null | undefined) {
  return pad ? `Controller connected (${pad.id.slice(0, 28)})` : 'No controller detected  -  press any button';
}

function syncPadStatus(pads = connectedPads()) {
  const statusEl = document.querySelector('#sh-pad-status');
  const status = controllerStatus(pads[0]);
  if (statusEl && statusEl.textContent !== status) {
    statusEl.textContent = status;
  }
}

function isShinyPaneActive(): boolean {
  return (
    !document.hidden &&
    document.documentElement.dataset['view'] === 'profile' &&
    Boolean(document.querySelector('.pf-pane[data-pfpane="shiny"].active'))
  );
}

function obsOption(v: string, label: string, cur: string): string {
  return `<option value="${v}"${v === cur ? ' selected' : ''}>${label}</option>`;
}

function injectObsLayoutControls() {
  if (document.querySelector('#pf-obs-layout-ctl')) {
    return;
  }

  const host = document.querySelector('.pf-team-tools') || document.querySelector('#pf-team-kpis');

  if (!host) {
    return;
  }

  const { layout, dir } = readObsLayout();

  const ctl = document.createElement('div');
  ctl.id = 'pf-obs-layout-ctl';
  ctl.className = 'pf-obs-ctl';
  ctl.innerHTML =
    `<label>Layout <select class="pf-select pf-select-sm" aria-label="OBS overlay layout" onchange="pfSetObsLayout('layout', this.value)">${obsOption(
      'both',
      'Team + Badges',
      layout,
    )}${obsOption('team', 'Team only', layout)}${obsOption('badges', 'Badges only', layout)}</select></label>` +
    `<label>Direction <select class="pf-select pf-select-sm" aria-label="OBS overlay direction" onchange="pfSetObsLayout('dir', this.value)">${obsOption(
      'row',
      'Row',
      dir,
    )}${obsOption('col', 'Column', dir)}</select></label>` +
    `<button type="button" class="pf-btn pf-btn-sm" onclick="pfCopyObsOverlayUrl()"><svg class="ui-ic" aria-hidden="true"><use href="#ic-clipboard"/></svg> Copy URL</button>`;
  host.append(ctl);
}

async function loadCardImg(src: string): Promise<HTMLImageElement | null> {
  return new Promise<HTMLImageElement | null>((res) => {
    if (!src) {
      res(null);

      return;
    }

    const im = new Image();
    im.onload = () => {
      res(im);
    };

    im.onerror = () => {
      res(null);
    };

    im.src = src;
  });
}

export function initProfileEnhancements(ctx: ProfileEnhCtx): {
  renderDashboard: () => void;
  renderShinyPro: () => void;
  renderLivingDexPanel: () => void;
  notifyTopbarSummary: () => void;
  loadFacilityTrainerIntoCalc: (venueId: string, trainerId: string) => void;
} {
  const w = window as any;

  // 1. ON-PAGE PROFILE DASHBOARD (16-Badge Shelf, Living Dex, Per-Gen Dex, Smart Forms)
  let dashGen = 1;
  let dashFilter: 'all' | 'caught' | 'missing' | 'shiny' = 'all';
  let advListOpen = false;
  let advPins: Array<string> = [];

  try {
    const raw = JSON.parse(localStorage.getItem(ADV_PINS_KEY) || '[]');

    if (Array.isArray(raw)) {
      advPins = raw.filter((id) => STORY_MILESTONES.some((m) => m.id === id));
    }
  } catch {
    /* ignore storage error */
  }

  const saveAdvPins = () => {
    try {
      localStorage.setItem(ADV_PINS_KEY, JSON.stringify(advPins));
    } catch {
      /* ignore storage error */
    }
  };

  function computeLivingDexSet(): Set<number> {
    const PF = ctx.getPF();
    const set = new Set<number>();

    const scan = (m: any) => {
      if (!m || m.egg) {
        return;
      }

      const d = Number(m.species || 0);

      if (d >= 1 && d <= 1025) {
        set.add(d);
      }
    };

    for (const m of PF.party || []) {
      scan(m);
    }

    const boxes = PF.boxes || {};

    for (const bi of Object.keys(boxes)) {
      const b = boxes[bi];

      if (b && Array.isArray(b.mons)) {
        for (const m of b.mons) {
          scan(m);
        }
      }
    }

    return set;
  }

  function getProvisionalShinies(): Set<number> {
    const SH = ctx.getSH();
    const PF = ctx.getPF();
    const saveShinies = new Set<number>();

    const scan = (m: any) => {
      if (m && !m.egg && m.shiny) {
        saveShinies.add(Number(m.species));
      }
    };

    for (const m of PF.party || []) {
      scan(m);
    }

    const boxes = PF.boxes || {};

    for (const bi of Object.keys(boxes)) {
      for (const m of boxes[bi]?.mons || []) {
        scan(m);
      }
    }

    const prov = new Set<number>();

    for (const h of SH.history || []) {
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

    for (const iid of PF.ownedItemIds || []) {
      const rec = map[String(iid)];

      if (rec?.[0]) {
        out.add(String(rec[0]).toLowerCase());
      }
    }

    return out;
  }

  function renderDashboard() {
    const root = document.querySelector('#pf-dashboard-root');

    if (!root) {
      return;
    }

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
    const badgeTile = (b: (typeof UNOVA_BADGES)[0], mask: number, regionCls: string) => {
      const got = Boolean(mask & (1 << b.bit)) || Boolean(ctx.TRK[`boss:${b.slug}`]);

      return (
        `<div class="pf-bg-tile ${regionCls}${got ? ' is-on' : ''}" style="--bg-col:${b.color}" title="${ctx.esc(b.name)} Badge · ${ctx.esc(b.leader)}">` +
        `<div class="pf-bg-gem text-[14px] [color:var(--bg-col,_#0284c7)] leading-[1]">${got ? '★' : '◇'}</div>` +
        `<div class="pf-bg-nm">${ctx.esc(b.name)}</div>` +
        `<div class="pf-bg-ldr text-[9.5px] [color:var(--muted,_#64748b)]">${ctx.esc(b.leader)}</div></div>`
      );
    };

    const uCount = UNOVA_BADGES.filter(
      (b) => Boolean(uMask & (1 << b.bit)) || Boolean(ctx.TRK[`boss:${b.slug}`]),
    ).length;

    const jCount = JOHTO_BADGES.filter(
      (b) => Boolean(jMask & (1 << b.bit)) || Boolean(ctx.TRK[`boss:${b.slug}`]),
    ).length;

    // 2. Smart Special & Battle Forms Checklist
    const hasRotom = caught.has(479);
    const hasArceus = caught.has(493);
    const hasSilvally = caught.has(773);
    const hasZygarde = caught.has(718);
    const platesOwned = ARCEUS_PLATES.filter((n) => itemNames.has(n.toLowerCase()));
    const memsOwned = SILVALLY_MEMORIES.filter((n) => itemNames.has(n.toLowerCase()));
    const megaEntries = Object.entries<[number, number, number, string]>(ctx.PF_DATA.megaStones || {});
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

        if (hasStone && hasBase) {
          gmaxDone++;
        }
      } else {
        megaTotal++;

        if (hasStone && hasBase) {
          megaDone++;
        }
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
        hint: hasSaveBag
          ? !hasArceus
            ? `Arceus not obtained (${platesOwned.length}/17 plates in bag)`
            : `Arceus + ${platesOwned.length}/17 Plates in bag`
          : 'Import a save to verify Bag plates',
      },
      {
        title: 'Silvally Memories (17)',
        done: hasSilvally ? memsOwned.length : 0,
        tot: 17,
        hint: hasSaveBag
          ? !hasSilvally
            ? `Silvally not obtained (${memsOwned.length}/17 memories in bag)`
            : `Silvally + ${memsOwned.length}/17 Memories in bag`
          : 'Import a save to verify Bag memories',
      },
      {
        title: `Mega Evolution Forms (${megaTotal})`,
        done: megaDone,
        tot: megaTotal || 1,
        hint: hasSaveBag
          ? `${megaDone}/${megaTotal} with both base Pokémon & Mega Stone`
          : 'Import a save to cross-check Mega Stones + base species',
      },
      {
        title: `G-Max Battle Gems (${gmaxTotal})`,
        done: gmaxDone,
        tot: gmaxTotal || 1,
        hint: hasSaveBag
          ? `${gmaxDone}/${gmaxTotal} with both base Pokémon & G-Max Stone`
          : 'Import a save to cross-check G-Max Stones + base species',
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
    if (!genRow) {
      return;
    }
    const genMons: Array<{ d: number; p: any; isCaught: boolean; isShiny: boolean; isProv: boolean }> = [];

    for (let d = genRow[2]; d <= genRow[3]; d++) {
      const forms = ctx.DEX_BY_DEXNUM[d];
      const p = forms?.[0];

      if (!p) {
        continue;
      }

      const isCaught = caught.has(d);
      const isShiny = shinies.has(d);
      const isProv = provShinies.has(d);

      if (dashFilter === 'caught' && !isCaught) {
        continue;
      }

      if (dashFilter === 'missing' && isCaught) {
        continue;
      }

      if (dashFilter === 'shiny' && !isShiny && !isProv) {
        continue;
      }

      genMons.push({ d, p, isCaught, isShiny, isProv });
    }

    const genTabsHtml = GEN_RANGES.map(([num, , lo, hi]) => {
      let gGot = 0;

      for (let d = lo; d <= hi; d++) {
        if (caught.has(d)) {
          gGot++;
        }
      }

      const gTot = hi - lo + 1;

      return (
        `<button type="button" class="pf-gen-btn${dashGen === num ? ' active' : ''}" onclick="pfDashSetGen(${num})">` +
        `<span>G${num}</span><small>${gGot}/${gTot}</small></button>`
      );
    }).join('');

    const livingPct = ((living.size / 1025) * 100).toFixed(1);
    const dexPct = ((caught.size / 1025) * 100).toFixed(1);

    // 4. Live "Next Story Objective" Tracker + Edge-Case Progress Pills (Rematch, Shadow Triad, School)
    const flagSet = new Set<number>(PF.activeFlags || []);
    const workVars = PF.workVars || {};
    const rematchDone = Boolean(PF.rematchStatus?.rematchComplete);
    const shadowWins = Number(PF.shadowTracker?.candidates || (flagSet.has(0x05_2b) ? 3 : 0));
    const schoolDone = Boolean(PF.schoolComplete || flagSet.has(0x30_90));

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

    const milestoneCtx = {
      unovaBadgeMask: uMask,
      johtoBadgeMask: jMask,
      firstLeague: Boolean(PF.firstLeague),
      johtoLeague: Boolean(PF.johtoLeague),
      activeFlags: flagSet,
      workVars,
      rematchComplete: rematchDone,
    };

    const arcLabel = ({ region, arc }: (typeof STORY_MILESTONES)[number]) =>
      ctx.esc(arc.startsWith(region + ' ') ? arc : region + ' · ' + arc);

    const advRow = (m: (typeof STORY_MILESTONES)[number]) => {
      const done = m.isDone(milestoneCtx);
      const isCur = nextObj?.id === m.id;
      const pinned = advPins.includes(m.id);
      const markHtml = done
        ? '<span class="icon-[lucide--check] size-3.5 inline-block align-middle" aria-hidden="true"></span>'
        : isCur
          ? '<span class="icon-[lucide--chevron-right] size-3.5 inline-block align-middle" aria-hidden="true"></span>'
          : '○';

      return (
        `<div class="pf-adv-row${done ? ' is-done' : ''}${isCur ? ' is-current' : ''}">` +
        `<span class="pf-adv-mark">${markHtml}</span>` +
        `<span class="pf-adv-txt"><small>${arcLabel(m)}</small>${ctx.esc(m.title)}</span>` +
        `<button type="button" class="pf-story-chip h-6 py-0 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground text-[10.5px] font-bold cursor-pointer transition-colors" onclick="jumpToGuideAnchor('${ctx.esc(m.anchor)}')">Open</button>` +
        `<button type="button" class="pf-adv-pin inline-grid place-items-center w-6 h-6 shrink-0${pinned ? ' is-on' : ''}" title="${pinned ? 'Unpin' : 'Pin'}" aria-pressed="${pinned}" onclick="${pinned ? 'pfUnpinAdventure' : 'pfPinAdventure'}('${m.id}')">${pinned ? '★' : '☆'}</button>` +
        `</div>`
      );
    };

    const pinnedMilestones = advPins
      .map((id) => STORY_MILESTONES.find((m) => m.id === id))
      .filter((milestone) => milestone !== undefined);

    const advPinsHtml =
      pinnedMilestones.length > 0 ? `<div class="pf-adv-pins">${pinnedMilestones.map(advRow).join('')}</div>` : '';

    const advListHtml =
      `<details class="pf-adv-list pf-wb-details"${advListOpen ? ' open' : ''} ontoggle="pfAdvListToggle(this.open)">` +
      `<summary class="pf-wb-summary"><span class="pf-disclose-ic icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span><span>Adventure Guide · All ${STORY_MILESTONES.length} Milestones</span></summary>` +
      `<div class="pf-adv-rows">${STORY_MILESTONES.map(advRow).join('')}</div>` +
      `</details>`;

    // Completion KPIs
    const trkKeyFn: (tid: number) => string =
      typeof w.trkKeyForTid === 'function' ? w.trkKeyForTid : (tid: number) => `tr:${tid}`;

    const defeatedTrKeys = new Set<string>();

    for (const tid of PF.trainerWins || []) {
      defeatedTrKeys.add(trkKeyFn(tid));
    }

    for (const k of Object.keys(ctx.TRK || {})) {
      if (ctx.TRK[k] && (k.startsWith('tr:') || k.startsWith('boss:'))) {
        defeatedTrKeys.add(k);
      }
    }

    const trainersDone = defeatedTrKeys.size;
    const trainersTotal = Number(ctx.PF_DATA.totalTrainers || 0);
    const zoneDex: Array<any> = Array.isArray(ctx.PF_DATA.zoneDex) ? ctx.PF_DATA.zoneDex : [];

    const zonesDone = zoneDex.filter((z) => {
      const all = new Set<number>((z[3] || []).flat());

      return all.size > 0 && [...all].every((id) => caught.has(id));
    }).length;

    const completionParts = [caught.size / 1025, (uCount + jCount) / 16];

    if (trainersTotal > 0) {
      completionParts.push(Math.min(1, trainersDone / trainersTotal));
    }

    if (zoneDex.length > 0) {
      completionParts.push(zonesDone / zoneDex.length);
    }

    const overallPct = ((completionParts.reduce((a, b) => a + b, 0) / completionParts.length) * 100).toFixed(1);
    const itemsOwned = (PF.ownedItemIds || []).length;

    // Level Caps reference
    const rawDiff = String(PF.difficulty || document.documentElement.dataset['diff'] || 'normal').toLowerCase();
    const capDiff: CapDifficulty = rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal';

    const capIdx = activeCapIndex({
      unovaBadgeMask: uMask,
      johtoBadgeMask: jMask,
      ghetsisDefeated: flagSet.has(0x03_75) || Boolean(PF.firstLeague),
      firstLeague: Boolean(PF.firstLeague),
      johtoVictoryRoadDone: Number(workVars[0x51_82] || 0) >= 1 || Boolean(PF.johtoLeague),
      johtoLeague: Boolean(PF.johtoLeague),
      redDefeated: flagSet.has(0x0a_fa),
    });

    const capNow = LEVEL_CAP_ROWS[capIdx]?.[capDiff === 'challenge' ? 'challenge' : 'normal'] ?? 100;

    let lastRegion = '';

    const capRowsHtml = LEVEL_CAP_ROWS.map((r, i) => {
      const regionHdr =
        r.region === lastRegion ? '' : `<tr class="is-reg"><td colspan="4">${ctx.esc(r.region)}</td></tr>`;

      lastRegion = r.region;

      return (
        `${regionHdr}<tr class="${i === capIdx && capDiff !== 'easy' ? 'is-now' : ''}">` +
        `<td>${ctx.esc(r.label)}</td>` +
        `<td class="num${capDiff !== 'easy' ? ' is-col' : ''}">${r.normal}</td>` +
        `<td class="num${capDiff === 'normal' ? ' is-col' : ''}">${r.normalAce}</td>` +
        `<td class="num${capDiff === 'challenge' ? ' is-col' : ''}">${r.challengeAce}</td>` +
        `</tr>`
      );
    }).join('');

    const levelCapsCardHtml =
      `<section class="pf-wb-band border-b border-border">` +
      `<div class="pf-wb-hdr">` +
      `<h3><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-shield"/></svg> Level Caps</h3>` +
      `<span class="pf-pill${capDiff === 'easy' ? '' : ' is-ok'}">${capDiff === 'easy' ? 'Easy · Caps OFF' : `${capDiff === 'challenge' ? 'Challenge' : 'Normal'} · Current Lv ${capNow}`}</span>` +
      `</div>` +
      `<div class="pf-wb-body">` +
      `<details class="pf-wb-details"${capDiff === 'easy' ? '' : ' open'}>` +
      `<summary class="pf-wb-summary"><span class="pf-disclose-ic icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span><span>Shared Edge EXP cap across Normal &amp; Challenge (boss Aces sit +1 in Normal, +1..+4 in Challenge up to Lv 99 Red). Easy Mode has no caps; Lv 100 after Red.</span></summary>` +
      `<table class="pf-cap-tbl"><thead><tr><th>Next Battle</th><th class="num">Cap</th><th class="num">Norm Ace</th><th class="num">Chal Ace</th></tr></thead><tbody>${capRowsHtml}</tbody></table>` +
      `</details>` +
      `</div>` +
      `</section>`;

    const dexNavHeldCardHtml =
      `<section class="pf-wb-band border-b border-border">` +
      `<div class="pf-wb-hdr">` +
      `<h3><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-bag"/></svg> DexNav &amp; Wild Held Items</h3>` +
      `<button type="button" class="pf-btn pf-btn-sm" onclick="jumpToGuideAnchor('app-wild-held')">Open Appendix <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></button>` +
      `</div>` +
      `<div class="pf-wb-body">` +
      `<p class="pf-muted m-0! text-[12.5px]! leading-[1.5]!">` +
      `Grass/surf held rates and DexNav search held rates can differ for the same species - use <b class="text-foreground">Compound Eyes</b> or <b class="text-foreground">Thief/Covet</b> when farming, and check the Wild Held Items appendix for ROM-backed drop odds.` +
      `</p>` +
      `</div>` +
      `</section>`;

    const storyCardHtml =
      `<section class="pf-wb-band pf-story-card border-b border-border">` +
      `<div class="pf-wb-hdr">` +
      `<h3><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-compass"/></svg> Next Story Objective <span class="pf-pill">${storyProg.completed}/${storyProg.total} Arcs</span></h3>` +
      `<div class="pf-row">` +
      `<span class="pf-pill${schoolDone ? ' is-ok' : ''}">School: ${schoolDone ? 'Done' : '-'}</span>` +
      `<span class="pf-pill${shadowWins >= 3 ? ' is-ok' : shadowWins > 0 ? ' is-warn' : ''}">Shadow Triad: ${shadowWins}/3</span>` +
      `<span class="pf-pill${rematchDone ? ' is-ok' : ''}">Rematch: ${rematchDone ? 'Cleared' : PF.hallCount !== null && PF.hallCount !== undefined ? `HoF ×${PF.hallCount}` : '-'}</span>` +
      `</div>` +
      `</div>` +
      `<div class="pf-wb-body">${advPinsHtml}${
        nextObj
          ? `<div class="pf-story-now flex items-center justify-between gap-3 flex-wrap">` +
            `<div class="pf-story-copy">` +
            `<div class="pf-story-arc font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg">${arcLabel(nextObj)}</div>` +
            `<b>${ctx.esc(nextObj.title)}</b>` +
            `<p>${ctx.esc(nextObj.guidance)}</p>` +
            `</div>` +
            `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="jumpToGuideAnchor('${ctx.esc(nextObj.anchor)}')">Open Chapter <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></button>` +
            `</div>` +
            (storyProg.upcoming.length
              ? `<div class="pf-story-up"><span>Up next:</span> ${storyProg.upcoming.map((u) => `<button type="button" class="pf-story-chip h-6 py-0 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground text-[10.5px] font-bold cursor-pointer transition-colors" onclick="jumpToGuideAnchor('${ctx.esc(u.anchor)}')">${ctx.esc(u.arc)}</button>`).join('')}</div>`
              : '')
          : `<div class="pf-story-now flex items-center justify-between gap-3 flex-wrap"><b><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-trophy"/></svg> All 21 Major Unova, Postgame &amp; Johto Story Arcs Complete!</b></div>`
      }${advListHtml}</div></section>`;

    injectObsLayoutControls();
    root.innerHTML =
      `<div class="pf-workbench rounded-[8px] border border-border bg-card overflow-hidden">${
        storyCardHtml
      }<section class="pf-dash-kpis" aria-label="Trainer progress">` +
      `<button type="button" onclick="openTrackerModal()" class="pf-dash-overall w-full flex cursor-pointer flex-col gap-2 border-0 border-b border-border bg-card px-4 py-3.5 text-left font-sans text-foreground transition-colors hover:bg-[var(--surface-elevated)]">` +
      `<span class="flex w-full items-center gap-2 text-[14px] font-bold">` +
      `<svg class="size-4 text-milestone-fg" aria-hidden="true"><use href="#ic-trophy"/></svg>` +
      `<span>Overall completion</span>` +
      `<b class="ml-auto font-mono text-[20px] font-bold leading-none text-milestone-fg tabular-nums">${overallPct}%</b>` +
      `</span>` +
      `<span aria-hidden="true" class="h-1 w-full overflow-hidden rounded-[2px] bg-[var(--secondary)]">` +
      `<span class="block h-full bg-primary" style="width:${overallPct}%"></span>` +
      `</span>` +
      `<span class="flex w-full flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[11.5px] font-medium text-muted-foreground">` +
      `<span>Dex · Badges${trainersTotal > 0 ? ' · Trainers' : ''}${zoneDex.length > 0 ? ` · ${zonesDone}/${zoneDex.length} zones` : ''}</span>` +
      `<span class="inline-flex items-center gap-0.5 font-mono text-[11px] font-bold text-milestone-fg">Open tracker <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></span>` +
      `</span>` +
      `</button>` +
      `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-[var(--border)] border-b border-border">` +
      `${progressCard('pokeball', ctx.esc(t('pf.nationalDex')), caught.size, `${dexPct}% caught <span class="whitespace-nowrap">· ${seen.size.toLocaleString()} seen</span>`, 1025, 'boxes')}` +
      `${progressCard('box', ctx.esc(t('pf.livingDex')), living.size, `${livingPct}% · ${ctx.esc(t('pf.partyAndPC'))}`, 1025, 'boxes')}` +
      `${progressCard('sparkle', 'Shiny Dex', shinies.size, provShinies.size ? `${provShinies.size} pending save sync` : 'Verified in Party + PC', undefined, 'team')}` +
      `${progressCard('badge', ctx.esc(t('pf.gymBadges')), uCount + jCount, `${uCount}/8 Unova <span class="whitespace-nowrap">· ${jCount}/8 Johto</span>`, 16, 'tracker')}` +
      `${progressCard('swords', 'Trainers', trainersDone, 'Wins in save + tracker', trainersTotal, 'trainers')}` +
      `${progressCard('bag', 'Items owned', itemsOwned, hasSaveBag ? 'Unique items in Bag, Party &amp; PC' : 'Import save for Bag data')}` +
      `</div>` +
      `</section>${levelCapsCardHtml}<section class="pf-wb-band pf-planner-band border-b border-border p-4 text-sm" data-planner></section>${
        dexNavHeldCardHtml
        // 16-Badge Shelf Band
      }<section class="pf-wb-band border-b border-border">` +
      `<div class="pf-wb-hdr"><h3><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-badge"/></svg> ${ctx.esc(t('pf.badges'))}</h3><span class="pf-pill">${uCount + jCount} / 16 Earned</span></div>` +
      `<div class="pf-wb-body">` +
      `<div class="pf-bg-sec-lbl">Unova League (${uCount}/8)</div>` +
      `<div class="pf-bg-grid grid grid-cols-[repeat(8,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden">${UNOVA_BADGES.map((b) => badgeTile(b, uMask, 'is-u')).join('')}</div>` +
      `<div class="pf-bg-sec-lbl mt-3!">Johto League (${jCount}/8)</div>` +
      `<div class="pf-bg-grid grid grid-cols-[repeat(8,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden">${JOHTO_BADGES.map((b) => badgeTile(b, jMask, 'is-j')).join('')}</div>` +
      `</div>` +
      `</section>` +
      // Smart Special & Battle Forms Checklist Band
      `<section class="pf-wb-band border-b border-border">` +
      `<div class="pf-wb-hdr"><h3><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-sparkle"/></svg> ${ctx.esc(t('pf.specialForms'))}</h3><span class="pf-pill">${hasSaveBag ? 'Bag + Species Verified' : 'Import Save for Bag Verification'}</span></div>` +
      `<div class="pf-sf-grid grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-px bg-[var(--border)]">${specialFormCards
        .map((c) => {
          const pct = Math.min(100, Math.round((c.done / Math.max(1, c.tot)) * 100));

          return (
            `<div class="pf-sf-tile${pct === 100 ? ' is-done' : ''}">` +
            `<div class="pf-sf-top flex justify-between items-baseline gap-1.5 text-[12px]"><b>${ctx.esc(c.title)}</b><span class="font-mono">${c.done}/${c.tot}</span></div>` +
            `<div class="pf-meter"><i style="width:${pct}%"></i></div>` +
            `<div class="pf-sf-hint text-[11px] text-muted-foreground mt-1.5 leading-[1.35]">${ctx.esc(c.hint)}</div></div>`
          );
        })
        .join('')}</div>` +
      `</section>` +
      // Per-Generation Interactive National Dex Band
      `<section class="pf-wb-band">` +
      `<div class="pf-wb-hdr">` +
      `<h3><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-book"/></svg> ${ctx.esc(t('pf.dexByGen'))} · ${ctx.esc(genRow[1])}</h3>` +
      `<div class="pf-seg-ctrl pf-gen-filts" role="tablist">${(['all', 'caught', 'missing', 'shiny'] as const)
        .map(
          (f) =>
            `<button type="button" class="pf-seg-btn${dashFilter === f ? ' active' : ''}" onclick="pfDashSetFilter('${f}')">${f.charAt(0).toUpperCase() + f.slice(1)}</button>`,
        )
        .join('')}</div>` +
      `</div>` +
      `<div class="pf-wb-body">` +
      `<div class="pf-gen-bar">${genTabsHtml}</div>` +
      `<div class="pf-gendex-grid grid grid-cols-[repeat(auto-fill,_minmax(54px,_1fr))] gap-1 p-0.5">${
        genMons.length
          ? genMons
              .map(({ d, p, isCaught, isShiny, isProv }) => {
                const spr = (isShiny || isProv ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '';

                return (
                  `<button type="button" class="pf-gd-cell${isCaught ? ' is-got' : ''}${isShiny ? ' is-sh' : ''}${isProv ? ' is-prov' : ''}" onclick="openDexModal(${p.i})" title="#${String(d).padStart(3, '0')} ${ctx.esc(p.n)}${isProv ? ' - Pending save verification' : ''}">` +
                  `<img src="${spr}" alt="${ctx.esc(p.n)}" loading="lazy" width="34" height="34" />` +
                  `<span>#${String(d).padStart(3, '0')}</span>` +
                  (isShiny || isProv
                    ? `<i class="pf-gd-star absolute top-0.5 right-[3px] [font-style:normal] text-[8.5px] text-amber-600 font-black">${isProv ? '✦?' : '✦'}</i>`
                    : '') +
                  `</button>`
                );
              })
              .join('')
          : `<div class="pf-muted col-span-full! p-3!">No Pokémon match this filter in ${ctx.esc(genRow[1])}.</div>`
      }</div>` +
      `</div>` +
      `</section></div>`;
    const upcoming: string[] = [];
    for (const m of capDiff === 'easy' || capIdx < 0 ? [] : PF.party || []) {
      if (!m?.level || m.egg) {
        continue;
      }
      const entry = ctx.dexLookup(m.species, m.form || 0);
      const moves = (entry?.ls || [])
        .filter(([lv]: number[]) => !!lv && lv > m.level && capNow >= lv)
        .map(([lv, mid]: [number, number]) => (ctx.MOVES[mid]?.[0] ? ctx.MOVES[mid][0] + ' at ' + lv : ''))
        .filter(Boolean);
      if (moves.length) {
        upcoming.push(entry.n + ' · ' + moves.join(', '));
      }
    }
    mountPlanner(
      root.querySelector('[data-planner]'),
      JSON.stringify([PF.trainer, PF.tid]),
      capIdx < 8 ? capIdx : 8,
      (id) => defeatedTrKeys.has(trkKeyFn(id)),
      ctx.esc,
      upcoming,
      new Set(
        [...living].flatMap((id) => {
          const name = ctx.dexLookup(id, 0)?.n;
          return name ? [name] : [];
        }),
      ),
      ctx.getTrainers(),
    );
  }

  w.pfDashSetGen = (g: number) => {
    dashGen = g;
    renderDashboard();
  };

  w.pfDashSetFilter = (f: 'all' | 'caught' | 'missing' | 'shiny') => {
    dashFilter = f;
    renderDashboard();
  };

  w.pfAdvListToggle = (open: boolean) => {
    advListOpen = open;
  };

  w.pfPinAdventure = (id: string) => {
    if (!STORY_MILESTONES.some((m) => m.id === id) || advPins.includes(id)) {
      return;
    }

    advPins = [...advPins, id];
    saveAdvPins();
    renderDashboard();
  };

  w.pfUnpinAdventure = (id: string) => {
    if (!advPins.includes(id)) {
      return;
    }

    advPins = advPins.filter((x) => x !== id);
    saveAdvPins();
    renderDashboard();
  };

  // 2. REAL .SAV LIVING DEX ORGANIZER & EXPORTER (inside PC Boxes tab)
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
    const root = document.querySelector('#pf-livingdex-root');

    if (!root) {
      return;
    }

    const importedBytes = ctx.getLastSaveBytes();
    const activeBytes = ldSourceBytes || importedBytes;
    const activeName = ldSourceBytes ? ldSourceName : ctx.getLastSaveName();

    let bodyHtml: string;

    if (!activeBytes) {
      bodyHtml = `<div class="pf-muted">Import a 1 MiB Boundless Black 2 save (<code>.sav</code> / <code>.dsv</code> / <code>.srm</code>) or select a fresh save file above to analyze and organize your 40 PC Boxes into a National Living Dex.</div>`;
    } else if (ldPlan) {
      const box = ldPlan.boxes[ldPreviewBox] || ldPlan.boxes[0];
      if (!box) {
        return;
      }

      const boxOpts = ldPlan.boxes
        .map((b) => {
          const occ = b.slots.filter((s) => !s.empty).length;

          return `<option value="${b.boxIndex}"${b.boxIndex === ldPreviewBox ? ' selected' : ''}>Box ${b.boxIndex + 1}: ${ctx.esc(b.name)} (${occ}/30)</option>`;
        })
        .join('');

      const slotsHtml = box.slots
        .map((s) => {
          if (s.empty) {
            return `<div class="pf-ld-slot is-empty">·</div>`;
          }
          if (s.isEgg) {
            return `<div class="pf-ld-slot is-egg" title="Egg">🥚</div>`;
          }
          const p = ctx.dexLookup(s.species || 1, s.form || 0);
          const spr = p ? (s.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '' : '';

          return (
            `<div class="pf-ld-slot${s.shiny ? ' is-sh' : ''}${s.overflow ? ' is-ovf' : ''}" title="#${s.species} ${ctx.esc(p?.n || '')}${s.overflow ? ' (Overflow)' : ''}">` +
            `<img src="${spr}" alt="" width="30" height="30" />` +
            `<span>${s.species}</span></div>`
          );
        })
        .join('');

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
          ? `<div class="pf-ld-warn mt-2 py-[7px] px-2.5 rounded-[8px] [background:rgba(245,_158,_11,_0.12)] [border:1px_solid_rgba(245,_158,_11,_0.4)] text-[11.5px] font-bold">⚠ ${ldPlan.overflowCount} extra Pokémon/eggs will temporarily sit in empty Living Dex slots from the end (nothing is lost).</div>`
          : '') +
        `<div class="pf-row mt-2.5 mx-0 mb-2!">` +
        `<select class="pf-select" onchange="pfLivingDexSelectBox(Number(this.value))">${boxOpts}</select>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="pfLivingDexDownloadBackup()"><span class="ui-ic icon-[lucide--download]" aria-hidden="true"></span> ${ctx.esc(t('ld.backup'))}</button>` +
        `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="pfLivingDexExport()"><span class="ui-ic icon-[lucide--download]" aria-hidden="true"></span> ${ctx.esc(t('ld.export'))}</button>` +
        `</div>` +
        `<div class="pf-ld-box-grid">${slotsHtml}</div>`;
    } else {
      bodyHtml =
        `<div class="pf-ld-ready">` +
        `<div class="pf-muted">Ready save: <b>${ctx.esc(activeName || 'imported.sav')}</b> (${(activeBytes.length / 1024).toFixed(0)} KiB). Sorting works on an in-memory copy  -  your original file is never modified, and your Party stays untouched.</div>` +
        `<label class="pf-ld-chk flex items-center gap-[7px] text-[12px] font-bold cursor-pointer"><input type="checkbox" id="pf-ld-confirm" /> I saved in-game, closed my emulator/3DS, and verified this file is up to date.</label>` +
        `<div class="pf-row"><button type="button" class="pf-btn pf-emerald" onclick="pfLivingDexAnalyze()">${ctx.esc(t('ld.analyze'))}</button></div>` +
        `</div>`;
    }

    root.innerHTML =
      `<details class="pf-ld-collapse w-full"${ldPlan ? ' open' : ''}>` +
      `<summary class="pf-ld-sum">` +
      `<div class="pf-ld-sum-l flex items-baseline gap-2 flex-wrap min-w-0"><b>${ctx.esc(t('ld.title'))}</b><span class="pf-muted">90-block CRC16 verified · 1 slot/species + regional forms · Party untouched</span></div>` +
      `<span class="pf-pill">${ldPlan ? `${ldPlan.uniqueLivingCount}/${ldPlan.livingTargetSlots} Planned` : activeBytes ? 'Save Ready' : 'Expand <span class="icon-[lucide--chevron-down] size-3 shrink-0" aria-hidden="true"></span>'}</span>` +
      `</summary>` +
      `<div class="pf-ld-body [padding:10px_13px_12px] [border-top:1px_solid_var(--border,_#e2e8f0)]">` +
      `<div class="pf-row justify-end! mb-2!"><label class="pf-btn pf-btn-sm cursor-pointer!">Choose Fresh Save…<input type="file" accept=".sav,.dsv,.srm" hidden onchange="pfLivingDexPickFile(this)" /></label></div>${
        bodyHtml
      }</div>` +
      `</details>`;
  }

  w.pfLivingDexPickFile = async (input: HTMLInputElement) => {
    const f = input.files?.[0];

    if (!f) {
      return;
    }

    ldSourceBytes = new Uint8Array(await f.arrayBuffer());
    ldSourceName = f.name;
    ldPlan = null;
    renderLivingDexPanel();
  };

  w.pfLivingDexAnalyze = () => {
    const chk = document.querySelector<HTMLInputElement>('#pf-ld-confirm');

    if (chk && !chk.checked) {
      ctx.pfToast('Please check the confirmation box first (ensure your emulator is closed).', 'err');

      return;
    }

    const bytes = ldSourceBytes || ctx.getLastSaveBytes();

    if (!bytes) {
      return;
    }

    try {
      ldPlan = planLivingDexSort(bytes, ctx.normSid, permanentRegionalFormsList());
      ldPreviewBox = 0;
      renderLivingDexPanel();
      ctx.pfToast(
        `Living Dex plan ready: ${ldPlan.uniqueLivingCount} unique entries, ${ldPlan.movedCount} moved (90/90 CRC blocks valid).`,
        'ok',
      );
    } catch (error: any) {
      ctx.pfToast(error?.message || 'Living Dex analysis failed.', 'err');
    }
  };

  w.pfLivingDexSelectBox = (bi: number) => {
    ldPreviewBox = bi;
    renderLivingDexPanel();
  };

  w.pfLivingDexDownloadBackup = () => {
    const bytes = ldSourceBytes || ctx.getLastSaveBytes();

    if (!bytes) {
      return;
    }

    const baseName = (ldSourceBytes ? ldSourceName : ctx.getLastSaveName()) || 'bb2-save.sav';
    downloadUint8(bytes, baseName.replace(/(\.[^.]+)$/, '-backup$1'));
  };

  w.pfLivingDexExport = () => {
    const bytes = ldSourceBytes || ctx.getLastSaveBytes();

    if (!bytes || !ldPlan) {
      return;
    }

    try {
      const sorted = exportLivingDexSave(bytes, ldPlan);
      const baseName = (ldSourceBytes ? ldSourceName : ctx.getLastSaveName()) || 'bb2-save.sav';

      const outName = /\.(sav|dsv|srm)$/i.test(baseName)
        ? baseName.replace(/(\.[^.]+)$/, '-living-dex$1')
        : `${baseName}-living-dex.sav`;

      downloadUint8(sorted, outName);
      ctx.pfToast(`Exported verified Living Dex save: ${outName}`, 'ok');
    } catch (error: any) {
      ctx.pfToast(error?.message || 'Living Dex export aborted.', 'err');
    }
  };

  // 3. BATTLE FACILITY -> DAMAGE CALC & GEN 5 SWITCH-IN AI BRIDGE
  const defaultMonMoves = (p: any): Array<number> => {
    if (!p) {
      return [33];
    }

    const mvs = (p.ls || [])
      .map((x: any) => x[1])
      .filter((mid: number) => ctx.MOVES[mid] && ctx.MOVES[mid][3] > 0)
      .slice(-4);

    return mvs.length > 0 ? mvs : [33];
  };

  function loadFacilityTrainerIntoCalc(venueId: string, trainerId: string) {
    const loadFrom = (fac: any) => {
      const v = fac?.venues?.find((x: any) => x.id === venueId);
      const tr = v?.trainers?.find((x: any) => x.id === trainerId);

      if (!tr) {
        return;
      }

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

      if (typeof w.setGuideView === 'function') {
        w.setGuideView('profile', 'calc');
      }

      ctx.onLoadEnemyTeam?.(`${v.name}: ${tr.name}`, slots);
    };

    const existing = getFacilitiesSync();

    if (existing) {
      loadFrom(existing);
    } else {
      ensureFacilitiesLoaded()
        .then(loadFrom)
        .catch(() => {});
    }
  }

  // 4. SHINY HUNT PRO: GAMEPAD BINDING, CUSTOM KEYBIND, MULTI-HUNT PARKING
  interface ShinyProState {
    keyCode: string;
    keyLabel: string;
    padBtn: number | null;
    paused: Array<{ pidx: number; name: string; count: number; updatedAt: string }>;
  }

  const shPro: ShinyProState = { keyCode: '', keyLabel: '', padBtn: null, paused: [] };

  const ShinyProPausedSchema = Schema.Struct({
    pidx: Schema.Finite,
    name: Schema.String,
    count: Schema.Finite,
    updatedAt: Schema.String,
  });
  const ShinyProStateSchema = Schema.Struct({
    keyCode: Schema.optionalKey(Schema.String),
    keyLabel: Schema.optionalKey(Schema.String),
    padBtn: Schema.optionalKey(Schema.Union([Schema.Finite, Schema.Null])),
    paused: Schema.optionalKey(Schema.Array(ShinyProPausedSchema)),
  });
  const decodeShinyProState = Schema.decodeUnknownOption(Schema.fromJsonString(ShinyProStateSchema));

  try {
    const raw = localStorage.getItem(SH_PRO_KEY);

    if (raw) {
      const decoded = decodeShinyProState(raw);
      if (Option.isSome(decoded)) {
        const v = decoded.value;
        if (typeof v.keyCode === 'string') {
          shPro.keyCode = v.keyCode;
        }
        if (typeof v.keyLabel === 'string') {
          shPro.keyLabel = v.keyLabel;
        }
        if (v.padBtn === null || (typeof v.padBtn === 'number' && Number.isFinite(v.padBtn))) {
          shPro.padBtn = v.padBtn;
        }
        if (v.paused) {
          shPro.paused = v.paused.map((entry) => ({ ...entry }));
        }
      }
    }
  } catch {
    /* ignore storage error */
  }

  const saveShPro = () => {
    try {
      localStorage.setItem(SH_PRO_KEY, JSON.stringify(shPro));
    } catch {
      /* ignore storage error */
    }
  };

  let shCaptureMode: '' | 'key' | 'pad' = '';
  let padRaf = 0;
  const prevPadButtons = new Map<string, Array<boolean>>();

  function shouldPollGamepads(pads = connectedPads()): boolean {
    if (document.hidden || pads.length === 0) {
      return false;
    }

    if (shCaptureMode === 'pad') {
      return true;
    }

    return shPro.padBtn !== null && shPro.padBtn !== undefined && isShinyPaneActive();
  }

  function stopPadLoop() {
    if (padRaf) {
      cancelAnimationFrame(padRaf);
      padRaf = 0;
    }
  }

  function pollGamepads() {
    padRaf = 0;

    const pads = connectedPads();
    syncPadStatus(pads);

    if (!shouldPollGamepads(pads)) {
      return;
    }

    for (const pad of pads) {
      if (!pad) {
        continue;
      }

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

    if (shouldPollGamepads()) {
      padRaf = requestAnimationFrame(pollGamepads);
    }
  }

  function startPadLoop() {
    const pads = connectedPads();
    syncPadStatus(pads);

    if (!shouldPollGamepads(pads)) {
      stopPadLoop();

      return;
    }

    if (!padRaf) {
      padRaf = requestAnimationFrame(pollGamepads);
    }
  }

  window.addEventListener('gamepadconnected', () => {
    prevPadButtons.clear();
    startPadLoop();
  });

  window.addEventListener('gamepaddisconnected', () => {
    prevPadButtons.clear();
    startPadLoop();
  });

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      stopPadLoop();
    } else {
      startPadLoop();
    }
  });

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

    // Check if next target was paused  -  resume it automatically!
    const existing = shPro.paused.find((x) => x.pidx === nextPidx);

    if (existing) {
      SH.count = existing.count;
      shPro.paused = shPro.paused.filter((x) => x.pidx !== nextPidx);
      saveShPro();
    }

    if (typeof origSelectTarget === 'function') {
      origSelectTarget(nextPidx);
    }

    renderShinyPro();
  };

  // Preserve speciesId on completed shiny hunt entries for provisional reconciliation
  const origMarkCaught = w.shMarkCaught;
  w.shMarkCaught = () => {
    const SH = ctx.getSH();
    const p = ctx.DEX_BY_I[SH.targetPidx];

    if (typeof origMarkCaught === 'function') {
      origMarkCaught();
    }

    if (p && SH.history?.[0] && !SH.history[0].speciesId) {
      SH.history[0].speciesId = p.d;
      ctx.saveSH();
    }

    renderDashboard();
  };

  const SHINY_MODAL_OPEN_SEL =
    'dialog[open], [role="dialog"][data-state="open"], .guide-modal.is-open, .atlas-modal.is-open';
  const SHINY_INTERACTIVE_SEL =
    'input, textarea, select, button, a, summary, [role="button"], [role="checkbox"], [role="combobox"], [contenteditable]';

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

    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) {
      return;
    }

    if (!isShinyPaneActive()) {
      return;
    }

    if (document.querySelector(SHINY_MODAL_OPEN_SEL)) {
      return;
    }

    if (isElement(e.target) && e.target.closest(SHINY_INTERACTIVE_SEL)) {
      return;
    }

    if (shPro.keyCode && e.code === shPro.keyCode) {
      e.preventDefault();
      ctx.shStep(1);

      return;
    }

    if (e.code === 'Space' || e.key === '+') {
      e.preventDefault();
      ctx.shStep(1);
    } else if (e.key === 'Backspace' || e.key === '-') {
      e.preventDefault();
      ctx.shStep(-1);
    }
  });

  function renderShinyPro() {
    const root = document.querySelector('#sh-pro-root');

    if (!root) {
      return;
    }

    startPadLoop();
    root.innerHTML =
      `<div class="sh-binds-bar flex flex-wrap gap-3 items-center px-4 py-2.5 border-b border-border bg-card text-[11.5px]">` +
      `<div class="sh-bind-grp">` +
      `<span class="inline-flex items-center gap-1.5 text-muted-foreground font-semibold"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sliders"/></svg> ${ctx.esc(t('sh.hotkey'))}:</span>` +
      `<button type="button" class="pf-btn pf-btn-sm${shCaptureMode === 'key' ? ' pf-emerald' : ''}" onclick="shStartBind('key')">${shCaptureMode === 'key' ? 'Press a key…' : ctx.esc(shPro.keyLabel || 'Bind Key')}</button>${
        shPro.keyCode ? `<button type="button" class="pf-btn pf-btn-sm" onclick="shClearBind('key')">×</button>` : ''
      }</div>` +
      `<div class="sh-bind-grp">` +
      `<span class="inline-flex items-center gap-1.5 text-muted-foreground font-semibold"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-gamepad"/></svg> ${ctx.esc(t('sh.gamepad'))}:</span>` +
      `<button type="button" class="pf-btn pf-btn-sm${shCaptureMode === 'pad' ? ' pf-emerald' : ''}" onclick="shStartBind('pad')">${shCaptureMode === 'pad' ? 'Press button…' : shPro.padBtn !== null && shPro.padBtn !== undefined ? 'Button ' + shPro.padBtn : 'Bind Button'}</button>${
        shPro.padBtn !== null && shPro.padBtn !== undefined
          ? `<button type="button" class="pf-btn pf-btn-sm" onclick="shClearBind('pad')">×</button>`
          : ''
      }<small class="pf-muted" id="sh-pad-status">${ctx.esc(controllerStatus(connectedPads()[0]))}</small>` +
      `</div>` +
      `</div>` +
      `<div class="sh-paused-sec">` +
      `<div class="px-4 py-2 border-b border-border bg-[var(--surface-elevated)] flex items-center justify-between">` +
      `<h4 class="sh-log-hdr m-0 font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">${ctx.esc(t('sh.pausedHunts'))} (${shPro.paused.length})</h4>` +
      `</div>${
        shPro.paused.length
          ? `<div class="pf-journal-list pf-flush-list">${shPro.paused
              .map(
                (h) =>
                  `<div class="pf-journal-item"><span><b>${ctx.esc(h.name)}</b> · <span class="font-mono tabular-nums">${h.count.toLocaleString()}</span> encounters <small class="pf-muted">(${ctx.esc(h.updatedAt)})</small></span>` +
                  `<span class="pf-row"><button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="shResumePaused(${h.pidx})">Resume</button>` +
                  `<button type="button" class="pf-btn pf-btn-sm" onclick="shDropPaused(${h.pidx})">×</button></span></div>`,
              )
              .join('')}</div>`
          : `<div class="pf-flush-empty">Switching targets automatically parks any active hunt here so you never lose progress.</div>`
      }</div>`;
  }

  w.shStartBind = (kind: 'key' | 'pad') => {
    shCaptureMode = shCaptureMode === kind ? '' : kind;
    renderShinyPro();

    if (kind === 'pad') {
      startPadLoop();
    }
  };

  w.shClearBind = (kind: 'key' | 'pad') => {
    if (kind === 'key') {
      shPro.keyCode = '';
      shPro.keyLabel = '';
    } else {
      shPro.padBtn = null;
    }

    saveShPro();
    renderShinyPro();
  };

  w.shResumePaused = (pidx: number) => {
    ctx.setShinyTargetCombo?.(pidx);
    w.shSelectTarget(pidx);
    ctx.shRender();
  };

  w.shDropPaused = (pidx: number) => {
    shPro.paused = shPro.paused.filter((x) => x.pidx !== pidx);
    saveShPro();
    renderShinyPro();
  };

  // 5. TRANSPARENT OBS OVERLAY URL GENERATOR (overlay.html#...)
  function buildObsOverlayUrl(): string {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const baseUrl = new URL(import.meta.env.BASE_URL || '/', location.origin);

    const team = ctx
      .getActiveParty()
      .slice(0, 6)
      .map((m) => {
        const p = ctx.dexLookup(m.species, m.form);
        const hp = m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100;
        const isShiny = Boolean(m.shiny);

        return {
          n: m.nickname || p?.n || `#${m.species}`,
          lv: m.level || 50,
          g: m.egg ? 2 : normalizeMonGender(m.gender),
          sh: isShiny,
          hp,
          spr: p?.s ? new URL(`${isShiny ? 'shiny' : 'mon'}/${p.s}.webp`, baseUrl).href : '',
        };
      });

    const { layout, dir } = readObsLayout();

    const payload = {
      tr: PF.trainer || 'Vol. II Trainer',
      dex: caught.size,
      ub: Number(PF.unovaBadgeMask || 0),
      jb: Number(PF.johtoBadgeMask || 0),
      team,
      layout,
      dir,
    };

    const bytes = new TextEncoder().encode(JSON.stringify(payload));
    let bin = '';
    bytes.forEach((b) => {
      bin += String.fromCharCode(b);
    });
    const b64 = btoa(bin).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
    const base = new URL('overlay.html', baseUrl).href;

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
      prompt(t('error.obs'), url);
    }
  };

  w.pfSetObsLayout = (key: 'layout' | 'dir', value: string) => {
    const next = { ...readObsLayout(), [key]: value };

    try {
      localStorage.setItem(OBS_LAYOUT_KEY, JSON.stringify(next));
    } catch {
      /* ignore storage error */
    }
  };

  injectObsLayoutControls();

  // 6. SHAREABLE TRAINER CARD PNG WITH FAVORITE SHINIES (UP TO 12) + PRIVACY TOGGLE
  let favShinies: Array<string> = []; // Array of `${species}-${form}`

  try {
    const raw = localStorage.getItem(FAV_SHINIES_KEY);

    if (raw) {
      favShinies = JSON.parse(raw);
    }
  } catch {
    /* ignore storage error */
  }

  let shareShowName = true;
  let shareShowId = false;

  function ownedShinyPool(): Array<{
    key: string;
    species: number;
    form: number;
    gender: number;
    name: string;
    spr: string;
  }> {
    const PF = ctx.getPF();
    const seen = new Set<string>();
    const out: Array<{ key: string; species: number; form: number; gender: number; name: string; spr: string }> = [];

    const pushMon = (m: any) => {
      if (!m || m.egg || !m.shiny) {
        return;
      }

      const k = `${m.species}-${m.form || 0}`;

      if (seen.has(k)) {
        return;
      }

      seen.add(k);
      const p = ctx.dexLookup(m.species, m.form || 0);

      if (!p) {
        return;
      }

      out.push({
        key: k,
        species: m.species,
        form: m.form || 0,
        gender: normalizeMonGender(m.gender),
        name: p.n,
        spr: ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] || '',
      });
    };

    for (const m of PF.party || []) {
      pushMon(m);
    }

    for (const bi of Object.keys(PF.boxes || {})) {
      for (const m of PF.boxes[bi]?.mons || []) {
        pushMon(m);
      }
    }

    return out;
  }

  function renderShareCardModal() {
    const body = document.querySelector('#pf-share-body');

    if (!body) {
      return;
    }

    const pool = ownedShinyPool();
    body.innerHTML =
      `<div class="pf-row mb-2.5!">` +
      `<label class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"><input type="checkbox" ${shareShowName ? 'checked' : ''} onchange="pfShareOpt('name',this.checked)" /> Show Trainer Name</label>` +
      `<label class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"><input type="checkbox" ${shareShowId ? 'checked' : ''} onchange="pfShareOpt('id',this.checked)" /> Show Trainer ID</label>` +
      `<button type="button" class="pf-btn pf-btn-sm" onclick="pfShareClearFavs()">Clear Shinies</button>` +
      `</div>` +
      `<div class="pf-muted text-[11.5px]! mb-2!">${ctx.esc(t('pf.favShinies'))}: <b>${favShinies.length}/12</b> selected (click to toggle, order preserved)</div>${
        pool.length
          ? `<div class="pf-fav-grid grid grid-cols-[repeat(auto-fill,_minmax(80px,_1fr))] gap-[5px] max-h-[260px] overflow-y-auto">${pool
              .map((s) => {
                const idx = favShinies.indexOf(s.key);

                return (
                  `<button type="button" class="pf-fav-tile${idx >= 0 ? ' active' : ''}" onclick="pfShareToggleFav('${s.key}')">` +
                  `<img src="${s.spr}" width="44" height="44" alt="" />` +
                  `<span>${ctx.esc(s.name)}${formatGenderBadgeHtml(s.gender, 'ml-0.5')}</span>` +
                  (idx >= 0 ? `<i>${idx + 1}</i>` : '') +
                  `</button>`
                );
              })
              .join('')}</div>`
          : `<div class="pf-muted text-[11.5px]! py-2 px-0!">No shiny Pokémon found in your imported Party or PC Boxes yet  -  your card will still include your 6-slot Team, Badges, and Pokédex stats.</div>`
      }<div class="pf-row mt-3! justify-end!">` +
      `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="pfDownloadEnhancedCardPng()"><span class="ui-ic icon-[lucide--download]" aria-hidden="true"></span> Download Trainer Card PNG</button>` +
      `</div>`;
  }

  w.pfExportTrainerCardPng = () => {
    const modal = document.querySelector<HTMLElement>('#pf-share-modal');

    if (!modal) {
      return w.pfDownloadEnhancedCardPng();
    }

    renderShareCardModal();
    openNativeDialog(modal);
  };

  w.pfCloseShareModal = () => {
    closeNativeDialog(document.querySelector<HTMLElement>('#pf-share-modal'));
  };

  w.pfShareOpt = (k: 'name' | 'id', val: boolean) => {
    if (k === 'name') {
      shareShowName = val;
    } else {
      shareShowId = val;
    }
  };

  w.pfShareClearFavs = () => {
    favShinies = [];

    try {
      localStorage.setItem(FAV_SHINIES_KEY, '[]');
    } catch {
      /* ignore storage error */
    }

    renderShareCardModal();
  };

  w.pfShareToggleFav = (key: string) => {
    const idx = favShinies.indexOf(key);

    if (idx !== -1) {
      favShinies.splice(idx, 1);
    } else if (favShinies.length < 12) {
      favShinies.push(key);
    }

    try {
      localStorage.setItem(FAV_SHINIES_KEY, JSON.stringify(favShinies));
    } catch {
      /* ignore storage error */
    }

    renderShareCardModal();
  };

  w.pfDownloadEnhancedCardPng = async () => {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();
    const living = computeLivingDexSet();
    const pool = ownedShinyPool();
    const chosenShinies = favShinies.map((k) => pool.find((s) => s.key === k)).filter(Boolean);
    const hasShowcase = chosenShinies.length > 0;

    const c = document.createElement('canvas');
    c.width = 960;
    c.height = hasShowcase ? 620 : 480;
    const g = c.getContext('2d');
    if (!g) {
      throw new Error(t('error.canvas'));
    }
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
    g.fillText('POKÉMON BOUNDLESS BLACK 2 VOL. II · TRAINER CARD', 34, 44);
    g.fillStyle = '#f8fafc';
    g.font = '900 34px system-ui';
    g.fillText(shareShowName ? PF.trainer || 'Vol. II Trainer' : 'Boundless Trainer', 34, 88);

    const uB = UNOVA_BADGES.filter((b) => Boolean((PF.unovaBadgeMask || 0) & (1 << b.bit))).length;
    const jB = JOHTO_BADGES.filter((b) => Boolean((PF.johtoBadgeMask || 0) & (1 << b.bit))).length;
    const curDiff = (PF.difficulty || document.documentElement.dataset['diff'] || 'normal').toUpperCase();
    g.fillStyle = '#94a3b8';
    g.font = 'bold 16px system-ui';
    const idPart =
      shareShowId && PF.tid !== null && PF.tid !== undefined ? `ID: ${String(PF.tid).padStart(5, '0')}   ·   ` : '';
    g.fillText(`${idPart}MODE: ${curDiff}   ·   BADGES: ${uB + jB}/16 (${uB}U / ${jB}J)`, 34, 120);

    g.fillStyle = '#38bdf8';
    g.font = '900 20px system-ui';
    g.fillText(
      `Dex: ${caught.size}/1,025   ·   Living: ${living.size}/1,025   ·   Shinies: ${(PF.shinySpeciesIds || []).length}`,
      34,
      158,
    );

    const team = ctx.getActiveParty().slice(0, 6);
    const teamEntries = team.map((m) => {
      const p = ctx.dexLookup(m.species, m.form);
      const spr = p ? (m.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '' : '';

      return { m, p, spr };
    });

    const [teamImgs, showcaseImgs] = await Promise.all([
      Promise.all(teamEntries.map((entry) => (entry.p ? loadCardImg(entry.spr) : Promise.resolve(null)))),
      hasShowcase
        ? Promise.all(chosenShinies.map((s) => (s ? loadCardImg(s.spr) : Promise.resolve(null))))
        : Promise.resolve<Array<HTMLImageElement | null>>([]),
    ]);

    for (let i = 0; i < teamEntries.length; i++) {
      const entry = teamEntries[i];
      if (!entry?.p) {
        continue;
      }

      const { m, p } = entry;
      const x = 34 + i * 150;
      const y = 190;
      g.fillStyle = 'rgba(255,255,255,0.08)';
      g.fillRect(x, y, 138, 176);
      g.strokeStyle = m.shiny ? '#fbbf24' : 'rgba(148,163,184,0.35)';
      g.lineWidth = 1.5;
      g.strokeRect(x, y, 138, 176);
      const im = teamImgs[i];

      if (im) {
        g.imageSmoothingEnabled = false;
        g.drawImage(im, x + 25, y + 14, 88, 88);
      }

      g.fillStyle = '#f8fafc';
      g.font = 'bold 14px system-ui';
      g.fillText((m.shiny ? '★ ' : '') + (m.nickname || p.n).slice(0, 13), x + 10, y + 128);
      g.fillStyle = '#94a3b8';
      g.font = '13px system-ui';
      g.fillText(`Lv ${m.level || 50}`, x + 10, y + 152);
      const cardGender = m.egg ? 2 : normalizeMonGender(m.gender);
      const cardGenderChar = formatGenderChar(cardGender);
      if (cardGenderChar) {
        g.fillStyle = cardGender === 0 ? '#38bdf8' : '#f472b6';
        g.font = 'bold 14px system-ui';
        g.fillText(cardGenderChar, x + 114, y + 152);
      }
    }

    if (hasShowcase) {
      g.fillStyle = '#fbbf24';
      g.font = 'bold 14px system-ui';
      g.fillText(`✦ FAVORITE SHINIES SHOWCASE (${chosenShinies.length})`, 34, 410);

      for (let i = 0; i < chosenShinies.length; i++) {
        const s = chosenShinies[i];
        if (!s) {
          continue;
        }
        const x = 34 + i * 74;
        const y = 426;
        g.fillStyle = 'rgba(251,191,36,0.09)';
        g.fillRect(x, y, 66, 90);
        g.strokeStyle = 'rgba(251,191,36,0.4)';
        g.lineWidth = 1;
        g.strokeRect(x, y, 66, 90);
        const im = showcaseImgs[i];

        if (im) {
          g.imageSmoothingEnabled = false;
          g.drawImage(im, x + 5, y + 6, 56, 56);
        }

        g.fillStyle = '#f8fafc';
        g.font = 'bold 10px system-ui';
        g.fillText(s.name.slice(0, 9), x + 5, y + 80);
      }
    }

    g.fillStyle = '#64748b';
    g.font = '12px system-ui';
    g.fillText(
      'Generated locally by Boundless Black 2 Vol. II Official Strategy Guide · Zero data uploaded',
      34,
      c.height - 26,
    );

    let dataUrl: string;

    try {
      dataUrl = c.toDataURL('image/png');
    } catch (error) {
      const msg =
        error instanceof DOMException && error.name === 'SecurityError'
          ? 'Could not export Trainer Card PNG due to browser canvas security restrictions.'
          : 'Could not export Trainer Card PNG.';
      ctx.pfToast(msg, 'err');

      return;
    }

    const a = document.createElement('a');
    a.href = dataUrl;
    a.download = `bb2-trainer-card-${(shareShowName ? PF.trainer || 'trainer' : 'trainer').replaceAll(/[^a-z0-9_-]/gi, '')}.png`;
    a.click();
    w.pfCloseShareModal();
  };

  // 7. BROADCAST LIVE SUMMARY TO PERSISTENT MINI-PROFILE & MINI-TEAM TOPBAR
  function notifyTopbarSummary() {
    const PF = ctx.getPF();
    const caught = ctx.getMergedCaughtSet();

    const party = ctx
      .getActiveParty()
      .slice(0, 6)
      .map((m) => {
        const p = ctx.dexLookup(m.species, m.form);

        return {
          pidx: p?.i || 1,
          name: m.nickname || p?.n || `#${m.species}`,
          level: m.level || 50,
          gender: m.egg ? 2 : normalizeMonGender(m.gender),
          shiny: Boolean(m.shiny),
          spr: p ? (m.shiny ? ctx.getShinyImg(p.s) || ctx.MON_IMG[p.s] : ctx.MON_IMG[p.s]) || '' : '',
          hpPct: m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100,
        };
      });

    window.dispatchEvent(
      new CustomEvent('bb2:profile-summary', {
        detail: {
          source: PF.source ?? null,
          trainer: PF.trainer || '',
          firstLeague: Boolean(PF.firstLeague),
          johtoLeague: Boolean(PF.johtoLeague),
          money: PF.money,
          playSeconds: PF.playSeconds,
          dexCaught: caught.size,
          party,
        },
      }),
    );
  }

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
