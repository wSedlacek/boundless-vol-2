import type { ShellTextWindow } from '../lib/shell-text';

// Sync edition and difficulty off-DOM inside #boot-page before unwrapping it into
// #ssr-shell so a streamed response can never paint a half-parsed .diff-cards grid.
const ds = document.documentElement.dataset;

function selectEdition(root: ParentNode): void {
  const activeLabel = root.querySelector('.edition-card.active .dc-cta-lbl')?.textContent;
  for (const card of root.querySelectorAll<HTMLElement>('[data-edition-card]')) {
    const active = card.dataset['editionCard'] === ds['edition'];
    card.classList.toggle('active', active);
    card.setAttribute('aria-checked', String(active));
    const label = card.querySelector('.dc-cta-lbl');
    if (label) {
      const idle = card.querySelector<HTMLElement>('.dc-cta')?.dataset['ctaIdle'];
      label.textContent = (active ? activeLabel : idle) ?? '';
    }
  }
}

function selectDifficulty(root: ParentNode): void {
  const difficulty = ds['diff'] === 'easy' || ds['diff'] === 'challenge' ? ds['diff'] : 'normal';
  const compact = window.matchMedia('(max-width: 760px)').matches;
  let panes = '';
  for (const card of root.querySelectorAll<HTMLElement>('.diff-card[data-diff-card]')) {
    const mode = card.dataset['diffCard'] || 'normal';
    const active = mode === difficulty;
    card.classList.toggle('active', active);
    card.setAttribute('aria-checked', String(active));
    const label = card.querySelector('.dc-cta-lbl');
    if (label) {
      const idle = card.querySelector<HTMLElement>('.dc-cta')?.dataset['ctaIdle'] || 'Select';
      const wide = active ? 'Active Difficulty' : idle;
      const short = active ? 'Active' : 'Select';
      label.textContent = compact ? short : wide;
    }
    const details = ['.dc-pitch', '.dc-specs', '.dc-who'].map((part) => card.querySelector(part)?.outerHTML ?? '');
    panes += `<div class="diff-mob-pane${active ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${!active}">${details.join('')}</div>`;
  }
  const detail = root.querySelector<HTMLElement>('#diff-mob-detail');
  if (detail && panes) {
    detail.dataset['diffCard'] = difficulty;
    detail.innerHTML = panes;
  }
}

const template = document.querySelector<HTMLTemplateElement>('#ssr-shell #boot-page');
if (template) {
  try {
    const cover = template.content.querySelector<HTMLTemplateElement>('#boot-cover-' + ds['edition']);
    cover?.replaceWith(cover.content);
    if (ds['view'] === 'patcher') {
      const patcher = template.content.querySelector<HTMLTemplateElement>('#boot-patcher');
      patcher?.replaceWith(patcher.content);
    }
    selectEdition(template.content);
    selectDifficulty(template.content);
    (window as ShellTextWindow).__bb2ShellText?.translate(template.content);
  } finally {
    template.replaceWith(template.content);
  }
}
