import { SYNC_PAGE as sync } from './page-routes';

// The HTML response and Svelte's pending state share one layout. Use the real
// page classes for wrapping, card order and breakpoints. No live IDs or actions.
const stats = ['Trainer ID', 'Play Time', 'Money', 'Difficulty / Starter', 'Current Location']
  .map(
    (label) => `<div class="pf-tc-kv"><span>${label}</span><b><i class="pf-sk inline-block h-2.5 w-2/5"></i></b></div>`,
  )
  .join('');

const cardHeading = (title: string, subtitle: string, status: string) => `
  <div class="pf-sc-head flex items-center justify-between gap-2.5">
    <div class="pf-sc-id"><span class="pf-sk size-9 shrink-0"></span>
      <div class="pf-sc-titles min-w-0"><h3>${title}</h3>
        <div class="pf-sc-sub text-xs text-muted-foreground mt-px truncate">${subtitle}</div>
      </div>
    </div>
    <span class="pf-sk pf-pill"><span class="invisible">${status}</span></span>
  </div>`;

export const syncBody = `  <div class="pf-host" inert>
    <div class="pf-shell w-full max-w-[1200px] min-w-0 box-border mx-auto mt-0! pt-0.5 mb-7 px-4.5 max-[720px]:mt-0! max-[720px]:px-2.5 max-[720px]:mb-4">
      <div class="sync-loading-body loading-preview" aria-busy="true">
        <div class="pf-tc">
          <div class="pf-tc-top flex items-center justify-between gap-2.5 flex-wrap mb-[11px]">
            <div class="pf-tc-id">
              <span class="pf-tc-ava pf-sk"></span>
              <div><div class="pf-tc-name"><span class="pf-sk text-transparent">Trainer Profile</span>
                <span class="pf-tc-stars inline-flex gap-1 invisible"><span class="pf-star">U★</span><span class="pf-star">J★</span></span></div>
                <div class="pf-tc-sub invisible">Imported from your Boundless Black 2 save file</div>
              </div>
            </div>
            <div class="pf-sk pf-tc-actions w-43 h-5"></div>
          </div>
          <div class="pf-tc-meta grid grid-cols-[repeat(5,_minmax(0,_1fr))] gap-2">${stats}</div>
        </div>
        <div class="pf-grid-2 pf-sync-grid">
          <div class="pf-card pf-sync-card">
            ${cardHeading('3DS LiveSync', 'Tap C-Gear, then ONLINE on your 3DS', 'Offline')}
            <div class="pf-sk"><div class="pf-qr-hero invisible">
              <span class="w-9 h-9 shrink-0"></span>
              <span class="pf-qr-copy"><b>Scan 3DS QR Code</b><span>Instant wireless connect via camera</span></span>
              <span class="icon-[lucide--chevron-right] size-4 shrink-0 text-muted-foreground" aria-hidden="true"></span>
            </div></div>
            <div class="pf-or-div flex items-center gap-2.5 text-xs font-extrabold uppercase tracking-wider text-muted-foreground -my-0.5">or enter your 3DS LAN IP</div>
            <div class="pf-sk h-[46px]"></div><div class="pf-sk">
              <div class="invisible flex items-center justify-between gap-2.5 py-2 px-3 border leading-none font-medium">
                <span class="pf-toggle-lbl min-w-0"><b>Auto-Follow Battles &amp; Zones</b><span>Auto-scrolls guide &amp; checks off progress live</span></span>
                <span class="w-8 shrink-0"></span>
              </div>
            </div><div class="pf-sk pf-ls-peers"></div><div class="pf-sk h-11"></div>
          </div>
          <div class="pf-card pf-sav-card">
            ${cardHeading('Local Save File', 'melonDS · DeSmuME · TwilightMenu++ · RetroArch', 'No File')}
            <div class="pf-sk flex-1">
              <div class="invisible flex flex-col items-center gap-2.5 border py-4.5 px-4 text-center leading-none font-medium">
                <span class="size-10"></span><div class="pf-sav-drop-copy flex flex-col gap-1 items-center">
                  <b>Drop your save file here</b><span>Supports <code>.sav</code> <code>.dsv</code> <code>.srm</code> · Click to browse</span>
                </div><span class="h-7 mt-0.5"></span>
              </div>
            </div>
            <div class="pf-sk pf-sav-foot min-h-11">
              <div class="pf-sav-priv-txt invisible pl-[35px] pr-3 py-1.5">
                <b>100% Local in Browser</b><span>Never uploaded · Imports Party, 40 PC Boxes &amp; Dex</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
`;

export const syncShell = `
<div class="sync-loading" aria-busy="true" aria-label="Loading LiveSync">
  <div class="pf-page-chrome w-full max-w-[1200px] min-w-0 box-border my-0 mx-auto py-0 px-4.5">
    <div class="pf-page-hdr">
      <div><div class="sec-eyebrow">${sync.eyebrow}</div><h2>${sync.title}</h2>
        <p class="pf-top-sub m-0 text-[12px] [color:var(--muted,_#64748b)] leading-[1.35]">${sync.subtitle}</p>
      </div>
      <span class="loading-preview pf-sk pf-export-btn h-8 w-26"></span>
    </div>
  </div>
  ${syncBody}
</div>`;
