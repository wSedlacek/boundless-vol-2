const sources = { act: '', ls: 'Lv', tm: 'TM', tutor: 'Tutor', egg: 'Src' };
type MoveTab = keyof typeof sources;

export function moveTables(active: string, rows: Record<MoveTab, () => string>, tabs: readonly MoveTab[]) {
  const headers: string[] = [];
  const panes: string[] = [];
  for (const tab of tabs) {
    const selected = tab === active;
    const source = sources[tab];
    const columns = [source, 'Move', 'Type', 'Cat', 'BP', 'Acc', 'PP'].filter(Boolean);
    const table = (part: 'head' | 'pane', body: string) => {
      const style = part === 'head' ? 'ls-head-tbl' : 'dex-mv-pane';
      return `<table class="ls-tbl${source ? '' : ' ls-tbl-mvs'} ${style}${selected ? ' active' : ''}" data-mv-${part}="${tab}">${body}</table>`;
    };
    headers.push(
      table('head', `<thead><tr>${columns.map((col) => `<th scope="col">${col}</th>`).join('')}</tr></thead>`),
    );
    panes.push(table('pane', `<tbody>${selected || tab === 'act' ? rows[tab]() : ''}</tbody>`));
  }
  return { headers: headers.join(''), panes: panes.join(''), visible: tabs.some((tab) => tab === active) };
}

export function moveTabs(hasActive: boolean): MoveTab[] {
  return hasActive ? ['act', 'ls', 'tm', 'tutor', 'egg'] : ['ls', 'tm', 'tutor', 'egg'];
}
