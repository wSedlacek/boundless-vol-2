import { esc } from '../../text-utils';
const progressIcons = {
  map: 'text-info',
  tm: 'text-violet-fg',
  grotto: 'text-success',
  gift: 'text-milestone-fg',
  trade: 'text-info',
  legend: 'text-milestone-fg',
  trophy: 'text-milestone-fg',
  compass: 'text-success',
  dna: 'text-violet-fg',
  globe: 'text-info',
  pokeball: 'text-info',
  box: 'text-success',
  sparkle: 'text-violet-fg',
  badge: 'text-milestone-fg',
  swords: 'text-destructive',
  bag: 'text-teal-fg',
};

export type TrackerCard = [
  icon: keyof typeof progressIcons,
  label: string,
  count: number,
  total: number,
  detail: string,
  action: string,
  tone: string,
];
export function trackerCard([icon, label, count, total, detail, action, tone]: TrackerCard) {
  return progressCard(icon, label, count, detail, total, { action, tone });
}
function percentage(count: number, total: number) {
  return total > 0 ? Math.min(100, Math.round((count / total) * 1000) / 10) : 0;
}
export function progressCard(
  icon: keyof typeof progressIcons,
  label: string,
  count: number,
  detail: string,
  total?: number,
  destination?: 'boxes' | 'team' | 'trainers' | 'tracker' | { action: string; tone: string },
) {
  const tracker = typeof destination === 'object' ? destination : undefined;
  const pct = percentage(count, total ?? 0);
  const classes =
    (tracker ? 'trk-cat-card gap-1.5' : 'pf-dash-kpi row-span-3 grid grid-rows-subgrid gap-y-2 p-2 min-[390px]:p-4') +
    ' min-w-0 rounded-none border-0 bg-card text-left font-sans text-foreground tabular-nums';
  const action =
    tracker?.action ?? (destination === 'tracker' ? 'openTrackerModal()' : `setGuideView('profile','${destination}')`);
  const start = destination
    ? `<button type="button" onclick="${esc(action)}" class="${classes} group cursor-pointer transition-colors hover:bg-[var(--surface-elevated)]">`
    : `<div class="${classes}">`;

  return `${start}
    <span class="flex w-full items-center gap-2 text-[12px] font-bold leading-tight text-foreground">
      <span class="grid size-6 shrink-0 place-items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] ${progressIcons[icon]}">
        <svg class="size-3.5" aria-hidden="true"><use href="#ic-${icon}"/></svg>
      </span>
      <span class="min-w-0 [overflow-wrap:anywhere]">${label}</span>
      ${destination ? '<span class="ml-auto icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground group-hover:text-foreground transition-colors" aria-hidden="true"></span>' : ''}
    </span>
    <span class="flex flex-wrap items-baseline gap-x-1.5 leading-none font-mono tabular-nums">
      <b class="${tracker ? 'text-[18px]' : 'text-[24px]'} font-bold tracking-tight text-foreground">${count.toLocaleString()}</b>
      ${total ? `<span class="text-[13px] font-semibold text-muted-foreground">/ ${total.toLocaleString()}</span>` : ''}
      ${tracker ? `<span class="ml-auto text-xs text-muted-foreground">${pct}%</span>` : ''}
    </span>
    ${tracker ? `<span aria-hidden="true" class="trk-cat-bar w-full"><span class="block trk-cat-fill ${tracker.tone}" style="width:${pct}%"></span></span>` : ''}
    <span class="text-[11.5px] font-medium leading-snug text-balance text-muted-foreground">${detail}</span>
  ${destination ? '</button>' : '</div>'}`;
}

type BreakdownEntry = { lbl: string; got: number; tot: number; cls?: string };
export function progressList(entries: readonly BreakdownEntry[], tone?: string) {
  return `<div class="trk-bk-list">${entries.map(({ lbl, got, tot, cls }) => progressRow(lbl, got, tot, tone ?? cls)).join('')}</div>`;
}
function progressRow(lbl: string, got: number, tot: number, cls?: string): string {
  const bp = percentage(got, tot);
  return (
    `<div class="trk-bk-row flex flex-col gap-0.5"><div class="trk-bk-top"><span>${esc(lbl)}</span><span>${got.toLocaleString()} / ${tot.toLocaleString()}</span></div>` +
    `<div class="trk-bk-bar h-[5px] bg-slate-200 rounded-full overflow-hidden"><div class="trk-bk-fill${cls ? ` ${cls}` : ''}" style="width:${bp}%"></div></div></div>`
  );
}
