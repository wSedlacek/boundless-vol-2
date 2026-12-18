// Picture-in-picture documents do not inherit the guide's styles.
import utilities from '../styles/overlays.css?inline';

function popup(title, classes, content) {
  return `<!doctype html><html><head><title>${title}</title><style>${utilities}</style></head>
    <body class="m-0 p-3 font-sans ${classes}">${content}</body></html>`;
}

export function teamCard(sprite, name, mon, hp) {
  const color = hp > 50 ? 'bg-[#22c55e]' : hp > 20 ? 'bg-[#eab308]' : 'bg-[#ef4444]';

  return `<div class="w-[124px] rounded-xl border-2 border-solid border-[#334155] bg-[#0f172a]/88 px-2.5 py-2 text-center text-[#f8fafc]">
    <img src="${sprite}" class="size-[68px] [image-rendering:pixelated]" alt="">
    <div class="truncate text-[13px] font-black">${mon.shiny ? '✨' : ''}${name}</div>
    <div class="text-[11px] text-[#94a3b8]">Lv ${mon.level || 50}</div>
    <div class="mt-1 h-[5px] overflow-hidden rounded-full bg-[#334155]">
      <div class="h-full ${color}" style="width:${hp}%"></div>
    </div>
  </div>`;
}

export function teamOverlay(cards) {
  return popup(
    'BB2 Redux OBS Team Overlay',
    'flex items-center gap-2.5 bg-[#00ff00]',
    cards || '<div class="text-[14px] font-bold text-black">No party Pokémon synced yet</div>',
  );
}

export function shinyCounter() {
  const button = 'm-1 cursor-pointer rounded-lg border-0 px-4 py-2 font-sans text-[15px] font-black';

  return popup(
    'BB2 Shiny Counter',
    'bg-[#0f172a] text-center text-[14px] font-bold text-[#f8fafc]',
    `
    <img id="i" class="size-16 [image-rendering:pixelated]" alt="">
    <div id="n"></div><div id="c" class="my-1 text-[40px] font-black">0</div>
    <button class="${button} bg-[#f59e0b] text-[#0f172a]" onclick="opener.shStep(1)">+1</button>
    <button class="${button} bg-[#334155] text-[#f8fafc]" onclick="opener.shStep(-1)">−1</button>`,
  );
}
