import entrance from '../assets/castelia/gym-1.webp';
import bridge from '../assets/castelia/gym-2.webp';
import upper from '../assets/castelia/gym-3.webp';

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
  const steps = route
    .map(
      ({ floor, next, image, title, start, path, arrow, hint, action, target }, index) =>
        `<li class="flex min-w-0 flex-col overflow-hidden rounded-xl border border-border bg-card text-card-foreground">
      <div class="flex items-center gap-2 px-3 py-2.5 text-sm font-bold">
        <span class="grid size-6 shrink-0 place-items-center rounded-full bg-amber-400 text-xs font-black text-zinc-950">${index + 1}</span>
        ${title}<span class="ml-auto whitespace-nowrap text-xs text-muted-foreground">${floor} → ${next}</span>
      </div>
      <div class="relative bg-slate-950">
        <img class="block h-auto w-full" width="1024" height="800" src="${image}" alt="Castelia Gym ${floor}, ${title}">
        <svg class="pointer-events-none absolute inset-0 size-full" viewBox="0 0 512 400" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path d="${path} ${arrow}" stroke="#18181b" stroke-width="14"/>
          <path d="${path} ${arrow}" stroke="#fbbf24" stroke-width="7"/>
          <circle cx="${start[0]}" cy="${start[1]}" r="12" fill="#34d399" stroke="#18181b" stroke-width="6"/>
        </svg>
      </div>
      <p class="m-0 grow px-3 py-2.5 text-[13px] leading-relaxed text-pretty">${hint}</p>
      <button type="button" ${target} class="flex min-h-11 items-center gap-2 border-0 border-t border-solid border-border bg-transparent px-3 text-left text-xs font-bold text-blue-700 dark:text-blue-300 hover:bg-muted">
        <span class="${index ? 'icon-[lucide--swords]' : 'icon-[lucide--droplet]'} size-4" aria-hidden="true"></span>${action}
        <span aria-hidden="true" class="ml-auto icon-[lucide--chevron-right] size-4"></span>
      </button>
    </li>`,
    )
    .join('');
  return `<div class="p-3">
    <div class="mb-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs font-semibold">
      <span class="inline-flex items-center gap-2"><span class="size-3 rounded-full bg-emerald-400 ring-2 ring-zinc-800"></span>Start here</span>
      <span class="inline-flex items-center gap-1"><span class="icon-[lucide--arrow-right] size-5 text-amber-500"></span>Walk into the cocoon</span>
      <a class="ak-link ml-auto" href="#zone-32">← Castelia City</a>
    </div>
    <ol class="m-0 grid list-none grid-cols-[repeat(auto-fit,minmax(min(100%,18rem),1fr))] gap-3 p-0" data-cocoon-route>
      ${steps}
      <li class="flex flex-col items-center justify-center gap-3 rounded-xl border border-border bg-muted/40 p-5 text-center">
        <img data-trspr="95" width="96" height="96" alt="" class="size-24 object-contain [image-rendering:pixelated]">
        <strong class="text-lg">Burgh’s studio</strong>
        <a class="ak-link rounded-lg bg-amber-400 px-4 py-3 text-sm font-bold text-zinc-950!" href="#boss-burgh">Battle guide →</a>
        <p class="max-w-64 text-pretty text-[13px] leading-relaxed">After the battle, drop through the hole on the left to return to the entrance.</p>
      </li>
    </ol>
  </div>`;
}
