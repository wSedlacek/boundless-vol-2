import entrance from '../assets/castelia/gym-1.webp';
import bridge from '../assets/castelia/gym-2.webp';
import upper from '../assets/castelia/gym-3.webp';
import { TRAINER_PORTRAIT_ART, getTrainerArtUrl } from './editorial-art';

// Coordinates use the renderer's 512 × 400 world-space frame. A visit is
// distinct from a floor: Jack sends the player back to Gary on the first floor.
const route = [
  {
    floor: '1F',
    next: '2F',
    image: entrance,
    title: 'Entrance',
    start: [264, 350],
    path: 'M264 350 V240',
    arrow: 'M249 255 L264 240 L279 255',
    hint: 'Get Fresh Water from Clyde. Walk north into the middle cocoon.',
    action: 'Fresh Water',
    target: 'data-item-link="freshwater"',
  },
  {
    floor: '2F',
    next: '3F',
    image: bridge,
    title: 'Silk bridge',
    start: [264, 223],
    path: 'M264 223 V249 H455 V109',
    arrow: 'M440 124 L455 109 L470 124',
    hint: 'Cross the bridge to the right. Pass Clarence and take the cocoon at the far end.',
    action: 'Harlequin Clarence',
    target: 'data-trainer-link="734"',
  },
  {
    floor: '3F',
    next: '1F',
    image: upper,
    title: 'East platform',
    start: [328, 131],
    path: 'M328 131 V276 H389',
    arrow: 'M374 261 L389 276 L374 291',
    hint: 'Walk down and right to draw Jack out. After the battle, enter his cocoon to drop back to 1F.',
    action: 'Harlequin Jack',
    target: 'data-trainer-link="735"',
  },
  {
    floor: '1F',
    next: '3F',
    image: entrance,
    title: 'East cocoon',
    start: [424, 117],
    path: 'M424 117 V143 H470 V94 H442',
    arrow: 'M457 79 L442 94 L457 109',
    hint: 'Beat Gary, then circle around to the right of the same cocoon. Walk left into its side entrance.',
    action: 'Harlequin Gary',
    target: 'data-trainer-link="736"',
  },
  {
    floor: '3F',
    next: 'Studio',
    image: upper,
    title: 'West platform',
    start: [184, 97],
    path: 'M184 97 V286 H35 V252 H55',
    arrow: 'M40 237 L55 252 L40 267',
    hint: 'Follow the silk down past Anders. Stand to the left of the far-left cocoon and walk right into it.',
    action: 'Harlequin Anders',
    target: 'data-trainer-link="737"',
  },
] as const;

export function casteliaGymRoute(): string {
  const burghArt = TRAINER_PORTRAIT_ART['burgh'];
  const burghVisualHtml = burghArt
    ? `<img src="${getTrainerArtUrl('burgh')}" width="${burghArt.width}" height="${burghArt.height}" alt="Gym Leader Burgh" loading="lazy" decoding="async" class="h-36 w-auto object-contain [filter:drop-shadow(0_12px_18px_rgba(0,0,0,.55))] pointer-events-none select-none" onerror="this.hidden=true">`
    : '<img data-trspr="95" width="96" height="96" alt="Gym Leader Burgh" class="size-24 object-contain [image-rendering:pixelated]">';

  const steps = route
    .map(({ floor, next, image, title, start, path, arrow, hint, action, target }, index) => {
      const stepNum = String(index + 1).padStart(2, '0');
      return `<li class="flex min-w-0 flex-col rounded-none border-0 bg-card text-card-foreground">
      <div class="flex items-center gap-2 border-b border-border bg-background/60 px-3 py-2">
        <span class="inline-grid h-5 min-w-6 shrink-0 place-items-center rounded-[3px] border border-border bg-[var(--surface-elevated)] px-1 font-mono text-[10px] font-bold tabular-nums text-milestone-fg">${stepNum}</span>
        <span class="truncate text-[12.5px] font-bold text-foreground">${title}</span>
        <span class="ml-auto whitespace-nowrap font-mono text-[10px] font-bold uppercase tracking-[0.06em] text-muted-foreground tabular-nums">${floor} · ${next}</span>
      </div>
      <div class="relative border-b border-border bg-[#050507]">
        <img class="block h-auto w-full" width="1024" height="800" src="${image}" alt="Castelia Gym ${floor}, ${title}">
        <svg class="pointer-events-none absolute inset-0 size-full" viewBox="0 0 512 400" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path d="${path} ${arrow}" stroke="#18181b" stroke-width="14"/>
          <path d="${path} ${arrow}" stroke="#fbbf24" stroke-width="7"/>
          <circle cx="${start[0]}" cy="${start[1]}" r="12" fill="#34d399" stroke="#18181b" stroke-width="6"/>
        </svg>
      </div>
      <p class="m-0 grow px-3 py-2.5 text-[12px] leading-[1.52] text-[var(--body-ink)] text-pretty">${hint}</p>
      <button type="button" ${target} class="appearance-none flex min-h-10 w-full items-center gap-2 rounded-none border-0 border-t border-solid border-border bg-background/50 px-3 py-2 text-left font-mono text-[11px] font-bold tracking-[0.02em] text-foreground transition-colors hover:bg-[var(--surface-elevated)] hover:text-milestone-fg cursor-pointer">
        <span class="${index ? 'icon-[lucide--swords]' : 'icon-[lucide--droplet]'} size-3.5 shrink-0 text-muted-foreground" aria-hidden="true"></span>
        <span class="truncate">${action}</span>
        <span aria-hidden="true" class="ml-auto icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground"></span>
      </button>
    </li>`;
    })
    .join('');

  return `<div class="p-3">
    <div class="mb-2.5 flex flex-wrap items-center gap-x-4 gap-y-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
      <span class="inline-flex items-center gap-2"><span class="size-2.5 rounded-full bg-emerald-400 ring-2 ring-zinc-800"></span>Start here</span>
      <span class="inline-flex items-center gap-1"><span class="icon-[lucide--arrow-right] size-4 text-amber-500"></span>Walk into the cocoon</span>
      <a class="ak-link ml-auto inline-flex items-center gap-1 rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-1 text-[10px] font-bold uppercase tracking-[0.06em] text-foreground no-underline transition-colors hover:border-primary hover:text-milestone-fg" href="#zone-32"><span class="icon-[lucide--chevron-left] size-3 shrink-0 opacity-75" aria-hidden="true"></span><span>Castelia City</span></a>
    </div>
    <ol class="m-0 grid list-none grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden p-0" data-cocoon-route>
      ${steps}
      <li class="flex min-w-0 flex-col items-center justify-between gap-3 rounded-none border-0 bg-card p-5 text-center [background:linear-gradient(180deg,_color-mix(in_oklch,_var(--primary)_9%,_var(--card)),_var(--card)_58%)]">
        <span class="font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-milestone-fg">FINAL CHAMBER · GYM 03</span>
        ${burghVisualHtml}
        <div class="flex flex-col items-center gap-2">
          <strong class="font-display text-[19px] font-extrabold leading-tight tracking-[-0.02em] text-foreground">Burgh’s Studio</strong>
          <a class="ak-link inline-flex items-center justify-center gap-1.5 rounded-[4px] border border-[var(--primary)] bg-[var(--surface-elevated)] px-4 py-2 font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-foreground no-underline transition-colors hover:bg-card hover:border-amber-400 hover:text-milestone-fg" href="#boss-burgh"><span>Battle guide</span><span class="icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-75" aria-hidden="true"></span></a>
        </div>
        <p class="m-0 max-w-64 text-pretty text-[11.5px] leading-[1.48] text-muted-foreground">After the battle, drop through the hole on the left to return to the entrance.</p>
      </li>
    </ol>
  </div>`;
}
