// Picture-in-picture and popup documents do not inherit the guide's styles.
const SHINY_COUNTER_CSS = [
  '*,*::before,*::after{box-sizing:border-box}',
  'body{margin:0;padding:12px;background:#0f172a;color:#f8fafc;text-align:center;font:700 14px/1.3 system-ui,-apple-system,sans-serif;user-select:none}',
  '#i{display:block;width:64px;height:64px;margin:0 auto 4px;object-fit:contain;image-rendering:pixelated}',
  '#n{font-size:13px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
  '#c{margin:4px 0 8px;font-size:40px;font-weight:900;line-height:1.1;font-variant-numeric:tabular-nums}',
  '.sh-btns{display:flex;justify-content:center;gap:8px}',
  '.sh-btn{cursor:pointer;border:0;border-radius:8px;padding:8px 16px;font:900 15px/1 system-ui,-apple-system,sans-serif}',
  '.sh-inc{background:#f59e0b;color:#0f172a}',
  '.sh-dec{background:#334155;color:#f8fafc}',
  '.sh-btn:hover{filter:brightness(1.08)}',
  '.sh-btn:active{transform:translateY(1px)}',
].join('');

export interface ShinyCounterElements {
  img: HTMLImageElement;
  name: HTMLDivElement;
  count: HTMLDivElement;
}

export function mountShinyCounter(win: Window, onStep: (delta: number) => void): ShinyCounterElements {
  const doc = win.document;
  doc.title = 'BB2 Shiny Counter';
  doc.head.textContent = '';
  doc.body.textContent = '';

  const mk = <K extends keyof HTMLElementTagNameMap>(tag: K): HTMLElementTagNameMap[K] => doc.createElement(tag);

  const style = mk('style');
  style.textContent = SHINY_COUNTER_CSS;
  doc.head.append(style);

  const img = mk('img');
  img.id = 'i';
  img.alt = '';

  const name = mk('div');
  name.id = 'n';

  const count = mk('div');
  count.id = 'c';
  count.textContent = '0';

  const row = mk('div');
  row.className = 'sh-btns';

  const incBtn = mk('button');
  incBtn.type = 'button';
  incBtn.className = 'sh-btn sh-inc';
  incBtn.textContent = '+1';
  incBtn.addEventListener('click', () => {
    onStep(1);
  });

  const decBtn = mk('button');
  decBtn.type = 'button';
  decBtn.className = 'sh-btn sh-dec';
  decBtn.textContent = '−1';
  decBtn.addEventListener('click', () => {
    onStep(-1);
  });

  row.append(incBtn, decBtn);
  doc.body.append(img, name, count, row);

  return { img, name, count };
}
