import type { ShellTextWindow } from '../lib/shell-text';

// Measure the header before the parser reaches the page. A streamed response
// can paint the profile or walkthrough before the final inline script runs.
const doc = document.documentElement;
const ds = doc.dataset;

function height(el: Element | null): number {
  return el ? Math.floor(el.getBoundingClientRect().height) : 0;
}

function center(el: HTMLElement): number {
  return el.offsetLeft + el.offsetWidth / 2;
}

function resolveEdition(): string {
  try {
    if (!ds['edition'] && (ds['view'] === 'vol3' || localStorage.getItem('bb2_guide_edition_v1') === 'vol3')) {
      return 'vol3';
    }
  } catch {
    // Storage can be blocked.
  }
  return ds['edition'] ?? 'vol2';
}

function unwrap(shell: Element, id: string): void {
  const template = shell.querySelector<HTMLTemplateElement>('#' + id);
  template?.replaceWith(template.content);
}

function selectTab(shell: Element, current: string, next: string): void {
  shell.querySelector(current)?.classList.remove('active');
  shell.querySelector(next)?.classList.add('active');
}

function measureHeader(shell: Element): void {
  const topbar = height(shell.querySelector('.topbar'));
  if (topbar <= 20) {
    return;
  }
  const ribbon = shell.querySelector('.qx-ribbon');
  const ribbonHeight = ribbon ? height(ribbon) : 40;
  const journey = height(shell.querySelector('#journey-dock'));
  const header = height(shell.querySelector('#site-header'));
  const total = header > 20 ? header : topbar + ribbonHeight + journey;
  for (const [name, value] of [
    ['--nav-h', topbar],
    ['--qx-h', ribbonHeight],
    ['--journey-h', journey],
    ['--topbar-h', total],
    ['--hdr-offset', total + 12],
  ] as const) {
    doc.style.setProperty(name, `${value}px`);
  }
  if (ds['ssrHash']) {
    ds['headerMeasured'] = '1';
  }
}

function showSavedProgress(shell: Element, edition: string): void {
  try {
    const pct = localStorage.getItem(edition === 'vol3' ? 'bb2_trk_pct_vol3_v1' : 'bb2_trk_pct_v1');
    if (pct && /^\d+(?:\.\d+)?$/.test(pct)) {
      const label =
        shell.querySelector('#tracker-btn .trk-pct-lbl') ?? shell.querySelector('#tracker-btn span:last-child');
      if (label) {
        label.textContent = `${pct}%`;
      }
      shell.querySelector<HTMLElement>('#tracker-btn')?.style.setProperty('--trk-pct', `${pct}%`);
    }
    const tracker = JSON.parse(localStorage.getItem('bb2_vol2_tracker_v1') ?? '{}');
    for (const step of shell.querySelectorAll<HTMLElement>('.j-step[data-boss]')) {
      if (tracker?.[`boss:${step.dataset['boss']}`]) {
        step.classList.add('cleared');
      }
    }
  } catch {
    // Progress appears once the app mounts.
  }
}

function placeJourney(shell: Element): void {
  const steps = [...shell.querySelectorAll<HTMLElement>('#journey-bar .j-step')];
  const fill = shell.querySelector<HTMLElement>('#journey-fill');
  const bar = shell.querySelector<HTMLElement>('#journey-bar');
  const [first] = steps;
  const last = steps.at(-1);
  if (steps.length < 2 || !first || !last || !fill) {
    return;
  }
  const target = ds['bootSection'] || location.hash.slice(1);
  const index = Math.max(
    0,
    steps.findIndex((step) => target && step.dataset['sec'] === target),
  );
  steps.forEach((step, i) => {
    step.classList.toggle('current', i === index);
    step.classList.toggle('passed', i < index);
  });
  const current = steps[index] ?? first;
  const track = fill.parentElement;
  if (track) {
    const start = center(first);
    const span = center(last) - start;
    track.classList.add('is-ready');
    if (span > 0) {
      const ratio = Math.max(0, Math.min(1, (center(current) - start) / span));
      track.style.left = `${start.toFixed(1)}px`;
      track.style.right = 'auto';
      track.style.width = `${span.toFixed(1)}px`;
      fill.style.transform = `scaleX(${ds['bootFill'] || ratio.toFixed(4)})`;
    } else {
      track.style.left = '0px';
      fill.style.transform = `scaleX(${ds['bootFill'] || (index / (steps.length - 1)).toFixed(4)})`;
      delete ds['pendingProgress'];
    }
  }
  if (bar && bar.scrollWidth > bar.clientWidth + 2) {
    const left = current.offsetLeft - bar.clientWidth / 2 + current.offsetWidth / 2;
    if (left > 36) {
      bar.scrollLeft = left;
    }
    const scroller = shell.querySelector<HTMLElement>('#journey-sc');
    if (scroller) {
      scroller.dataset['sfL'] = bar.scrollLeft > 3 ? '1' : '0';
      scroller.dataset['sfR'] = bar.scrollWidth - bar.clientWidth - bar.scrollLeft > 3 ? '1' : '0';
    }
  }
}

const shell = document.getElementById('ssr-shell');
if (shell) {
  const edition = resolveEdition();
  ds['edition'] = edition;
  unwrap(shell, 'boot-header-' + edition);
  if (ds['view'] === 'guide' || ds['view'] === 'patcher') {
    unwrap(shell, 'boot-mobile-nav');
  }
  if (ds['view'] === 'patcher') {
    selectTab(shell, '.qx-tab.active', '#tb-tools-btn');
    selectTab(shell, '.mob-bnav-btn.active', '#mob-bnav-tools');
    const chapter = shell.querySelector('.tb-mob-ch-lbl');
    if (chapter) {
      chapter.textContent = 'Index';
    }
  }
  if (ds['syncBoot']) {
    selectTab(shell, '.qx-tab', '#tb-prof-btn');
  }
  (window as ShellTextWindow).__bb2ShellText?.translate(shell);
  measureHeader(shell);
  showSavedProgress(shell, edition);
  placeJourney(shell);
}
