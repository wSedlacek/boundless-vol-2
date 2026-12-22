<script lang="ts">
  import { story } from '$lib/campaign-story';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import data from '../../../research/snapshots/methodology_snapshot.json';

  const tabs = [
    {
      key: 'levels',
      label: 'Level limits by badge',
      caption:
        'On Normal and Challenge, your level limit rises from 62 at Iris to 66 when you begin Johto and reaches 95 for Red. After Morty, the next five Gyms use your badge count to set the limit. Whichever you choose first starts at 72, and the last reaches 80.',
    },
    {
      key: 'difficulty',
      label: 'How opponents train',
      caption:
        'Effort values (EVs) are training points that raise a Pokémon’s stats. Opponents have none on Easy. On Normal, most have 56 to 312 points. Only the aces of Iris, Lance and Red get all 508. On Challenge, opponents reach 508 at Drayden. By then you can buy Vitamins and Power Items to train your own team.',
    },
    {
      key: 'vol3',
      label: 'Vol. III · 3-Act curve',
      caption:
        'Vol. III adds Act I (Black 1 Unova, Lv 15 to 58) ahead of Vol. II’s two-year timeskip. Defeating N and Ghetsis seals your Act I roster in the Legacy Vault so Act II starts fresh at Lv 5 for Cheren (13) through Iris (62), then reunites both teams for Johto (66 to 95).',
    },
  ] as const;

  let activeTab = $state(0);

  const stops = data.campaign;
  const act1Stops = data.vol3.act1Campaign;
  const trilogyStops = [
    ...act1Stops.map((s) => ({ ...s, dynamic: false, pinnacle: s.name === 'N & Ghetsis' })),
    ...stops.map((s) => ({ name: s.name, cap: s.cap, region: s.region, dynamic: s.dynamic, pinnacle: s.pinnacle })),
  ];
  const chartW = 760;
  const chartH = 306;
  const padL = 48;
  const padR = 24;
  const padT = 42;
  const padB = 56;
  const plotW = chartW - padL - padR;
  const plotH = chartH - padT - padB;
  const evPadT = 62;
  const evPlotH = chartH - evPadT - padB;

  const xPos = (i: number) => padL + (i / (stops.length - 1)) * plotW;
  const xTri = (i: number) => padL + (i / (trilogyStops.length - 1)) * plotW;
  const yLevel = (lv: number) => padT + plotH - (lv / 100) * plotH;
  const yEv = (ev: number) => evPadT + evPlotH - (ev / 520) * evPlotH;

  const levelPath = stops
    .map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yLevel(s.cap).toFixed(1)}`)
    .join(' ');
  const levelArea = `${levelPath} L ${xPos(stops.length - 1).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xPos(0).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;

  const act1TriPath = act1Stops
    .map((s, i) => `${i === 0 ? 'M' : 'L'} ${xTri(i).toFixed(1)} ${yLevel(s.cap).toFixed(1)}`)
    .join(' ');
  const act1TriArea = `${act1TriPath} L ${xTri(act1Stops.length - 1).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xTri(0).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;
  const act23TriPath = stops
    .map((s, i) => `${i === 0 ? 'M' : 'L'} ${xTri(act1Stops.length + i).toFixed(1)} ${yLevel(s.cap).toFixed(1)}`)
    .join(' ');
  const act23TriArea = `${act23TriPath} L ${xTri(trilogyStops.length - 1).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xTri(act1Stops.length).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;

  const evPath = (key: 'easyEv' | 'normalEv' | 'challengeEv') =>
    stops.map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yEv(s[key]).toFixed(1)}`).join(' ');

  const act2Start = stops.findIndex((s) => s.dynamic);
  const act2End = stops.reduce((last, s, i) => (s.dynamic ? i : last), -1);
  const johtoStart = stops.findIndex((s) => s.region === 'Johto');

  const labeledStops = new Set(['Cheren', 'Burgh', 'Clay', 'Drayden', 'Iris', 'Chuck', 'Act II #3', 'Lance', 'Red']);
  const triLabeled = new Set([0, 4, 7, 9, 10, 14, 19, 20, 24, 28]);

  const modes = [
    {
      name: 'Easy',
      icon: 'icon-[lucide--feather] text-teal-600 dark:text-teal-400',
      rules:
        'You can train past the next Leader’s level and use items from your Bag in battle. If you choose Shift, you can switch for free after a knockout. Opponents only account for attacks they have seen you use.',
    },
    {
      name: 'Normal',
      icon: 'icon-[lucide--shield] text-info',
      rules:
        'Your level limit rises as you progress. A Leader’s strongest Pokémon can be one level above it. During trainer battles you cannot open your Bag, and switching after a knockout costs a turn. Your Pokémon can still use held items.',
    },
    {
      name: 'Challenge',
      icon: 'icon-[lucide--flame] text-warning',
      rules:
        'The same limits apply to you, but opponents can be up to four levels higher. Eighteen major trainers bring different teams. They can consider every move your active Pokémon knows before you use it, so a surprise attack is harder to pull off.',
    },
  ] as const;
</script>

<section id="methodology-campaign" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
  <h2>{story('johto')}</h2>
  <p class="max-w-3xl">{story('curve')}</p>

  <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
    <div
      class="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5 sm:px-5"
    >
      <h3>Campaign progression from Aspertia to Mt. Silver</h3>
      <SegmentedControl label="Campaign progression" options={tabs.map((tab) => tab.label)} bind:selected={activeTab} />
    </div>

    <div class="overflow-x-auto p-4 sm:p-5">
      {#if activeTab === 0}
        <svg
          viewBox="0 0 {chartW} {chartH}"
          class="h-auto w-full min-w-[560px]"
          role="img"
          aria-label="Edge EXP level cap curve across 19 major Unova and Johto stops from Cheren at level 13 to Iris at level 62, dynamic Act II Johto Gyms from 72 to 80, Lance at 90 and Red at 95."
        >
          <!-- Horizontal gridlines -->
          {#each [0, 20, 40, 60, 80, 100] as tick (tick)}
            <line
              x1={padL}
              y1={yLevel(tick)}
              x2={chartW - padR}
              y2={yLevel(tick)}
              stroke="var(--border)"
              stroke-dasharray={tick === 0 ? undefined : '3 3'}
            />
            <text
              x={padL - 8}
              y={yLevel(tick) + 4}
              text-anchor="end"
              fill="var(--muted-foreground)"
              font-size="11"
              font-family="var(--font-mono)"
            >
              {tick}
            </text>
          {/each}

          <!-- Dynamic Act II Johto band -->
          <rect
            x={xPos(act2Start) - 12}
            y={padT}
            width={xPos(act2End) - xPos(act2Start) + 24}
            height={plotH}
            rx="4"
            fill="#f59e0b1c"
            stroke="#f59e0b66"
            stroke-dasharray="4 3"
          />
          <text
            x={(xPos(act2Start) + xPos(act2End)) / 2}
            y={padT + plotH - 25}
            text-anchor="middle"
            fill="var(--foreground)"
            font-size="10.5"
            font-weight="700"
          >
            Open Act II
          </text>
          <text
            x={(xPos(act2Start) + xPos(act2End)) / 2}
            y={padT + plotH - 11}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10"
            font-weight="600"
            font-family="var(--font-mono)"
          >
            72 → 80
          </text>

          <!-- Unova / Johto divider -->
          <line
            x1={(xPos(johtoStart - 1) + xPos(johtoStart)) / 2}
            y1={padT - 12}
            x2={(xPos(johtoStart - 1) + xPos(johtoStart)) / 2}
            y2={padT + plotH}
            stroke="var(--muted-foreground)"
            stroke-dasharray="4 4"
          />
          <text
            x={xPos(4.5)}
            y="16"
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="11"
            font-weight="700"
          >
            UNOVA (LV 13 → 62)
          </text>
          <text
            x={xPos(14)}
            y="16"
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="11"
            font-weight="700"
          >
            JOHTO (LV 66 → 95)
          </text>

          <!-- Level curve area & line -->
          <path d={levelArea} fill="#0ea5e918" />
          <path d={levelPath} fill="none" stroke="#0ea5e9" stroke-width="2.5" stroke-linejoin="round" />

          {#each stops as s, i (s.name)}
            {@const cx = xPos(i)}
            {@const cy = yLevel(s.cap)}
            <circle
              {cx}
              {cy}
              r={s.pinnacle ? 5 : 3.5}
              fill={s.dynamic ? '#f59e0b' : s.pinnacle ? '#fbbf24' : '#0ea5e9'}
              stroke="var(--card)"
              stroke-width="1.5"
            />
            {#if labeledStops.has(s.name)}
              <text
                x={cx}
                y={cy - 10}
                text-anchor="middle"
                fill="var(--foreground)"
                font-size="10.5"
                font-weight="700"
                font-family="var(--font-mono)"
              >
                {s.cap}
              </text>
              <text
                x={cx}
                y={padT + plotH + 18}
                text-anchor="middle"
                fill="var(--muted-foreground)"
                font-size="10.5"
                font-weight="600"
              >
                {s.name}
              </text>
            {/if}
          {/each}
        </svg>
      {:else if activeTab === 1}
        <svg
          viewBox="0 0 {chartW} {chartH}"
          class="h-auto w-full min-w-[560px]"
          role="img"
          aria-label="Enemy team EV escalation across Easy (0 EV), Normal (56 to 312 EV with 508 EV on Pinnacle Aces Iris, Lance and Red) and Challenge (96 to 508 EV from Drayden onward), with Castelia and Driftveil player tool unlocks marked before Challenge peaks."
        >
          {#each [0, 128, 256, 384, 508] as tick (tick)}
            <line
              x1={padL}
              y1={yEv(tick)}
              x2={chartW - padR}
              y2={yEv(tick)}
              stroke="var(--border)"
              stroke-dasharray={tick === 0 ? undefined : '3 3'}
            />
            <text
              x={padL - 8}
              y={yEv(tick) + 4}
              text-anchor="end"
              fill="var(--muted-foreground)"
              font-size="11"
              font-family="var(--font-mono)"
            >
              {tick}
            </text>
          {/each}

          <!-- Player Tool Unlock pins -->
          {#each stops as s, i (s.name)}
            {#if s.unlock}
              <line
                x1={xPos(i)}
                y1={i === 2 ? 24 : 48}
                x2={xPos(i)}
                y2={evPadT + evPlotH}
                stroke="#14b8a6"
                stroke-width="1.5"
                stroke-dasharray="4 3"
              />
              <rect
                x={xPos(i) - 4}
                y={i === 2 ? 4 : 28}
                width="216"
                height="20"
                rx="4"
                fill="var(--surface-elevated)"
                stroke="#14b8a6"
                stroke-width="1"
              />
              <text
                x={xPos(i) + 6}
                y={(i === 2 ? 4 : 28) + 13.5}
                fill="var(--foreground)"
                font-size="10"
                font-weight="700"
              >
                {i === 2 ? 'Castelia: Mints, Capsule, Candy' : 'Driftveil: Power Items & Vitamins'}
              </text>
            {/if}
          {/each}

          <!-- Three difficulty EV lines -->
          <path d={evPath('easyEv')} fill="none" stroke="#14b8a6" stroke-width="2.25" stroke-dasharray="5 3" />
          <path d={evPath('normalEv')} fill="none" stroke="#0ea5e9" stroke-width="2.5" stroke-linejoin="round" />
          <path d={evPath('challengeEv')} fill="none" stroke="#f59e0b" stroke-width="2.75" stroke-linejoin="round" />

          {#each stops as s, i (s.name)}
            {@const cx = xPos(i)}
            <circle {cx} cy={yEv(s.challengeEv)} r="3.5" fill="#f59e0b" stroke="var(--card)" stroke-width="1.25" />
            <circle {cx} cy={yEv(s.normalEv)} r="3.5" fill="#0ea5e9" stroke="var(--card)" stroke-width="1.25" />
            {#if s.pinnacle}
              <!-- Pinnacle Ace 508 EV marker on Normal -->
              <polygon
                points="{cx},{yEv(s.normalAceEv) - 6} {cx + 6},{yEv(s.normalAceEv)} {cx},{yEv(s.normalAceEv) + 6} {cx -
                  6},{yEv(s.normalAceEv)}"
                fill="#0ea5e9"
                stroke="var(--card)"
                stroke-width="1.5"
              />
            {/if}
            {#if labeledStops.has(s.name)}
              <text
                x={cx}
                y={padT + plotH + 18}
                text-anchor="middle"
                fill="var(--muted-foreground)"
                font-size="10.5"
                font-weight="600"
              >
                {s.name}
              </text>
            {/if}
          {/each}

          <!-- Legend at bottom of SVG -->
          <g transform="translate({padL}, {chartH - 12})" font-size="11" font-weight="650">
            <line x1="0" y1="-4" x2="18" y2="-4" stroke="#f59e0b" stroke-width="2.5" />
            <text x="24" y="0" fill="var(--foreground)">Challenge team EVs</text>
            <line x1="168" y1="-4" x2="186" y2="-4" stroke="#0ea5e9" stroke-width="2.5" />
            <text x="192" y="0" fill="var(--foreground)">Normal team EVs (◆ Pinnacle Ace 508)</text>
            <line x1="452" y1="-4" x2="470" y2="-4" stroke="#14b8a6" stroke-width="2.25" stroke-dasharray="5 3" />
            <text x="476" y="0" fill="var(--foreground)">Easy (0 EV)</text>
          </g>
        </svg>
      {:else}
        <svg
          viewBox="0 0 {chartW} {chartH}"
          class="h-auto w-full min-w-[560px]"
          role="img"
          aria-label="Vol. III 24-badge three-act level cap curve: Act I Black 1 Unova from Striaton at level 15 to N and Ghetsis at 58, Legacy Vault timeskip reset, Act II Black 2 Unova from Cheren at 13 to Iris at 62, and Act III Johto from Chuck at 66 to Red at 95."
        >
          {#each [0, 20, 40, 60, 80, 100] as tick (tick)}
            <line
              x1={padL}
              y1={yLevel(tick)}
              x2={chartW - padR}
              y2={yLevel(tick)}
              stroke="var(--border)"
              stroke-dasharray={tick === 0 ? undefined : '3 3'}
            />
            <text
              x={padL - 8}
              y={yLevel(tick) + 4}
              text-anchor="end"
              fill="var(--muted-foreground)"
              font-size="11"
              font-family="var(--font-mono)"
            >
              {tick}
            </text>
          {/each}

          <!-- Dynamic Johto band -->
          <rect
            x={xTri(act1Stops.length + act2Start) - 8}
            y={padT}
            width={xTri(act1Stops.length + act2End) - xTri(act1Stops.length + act2Start) + 16}
            height={plotH}
            rx="4"
            fill="#f59e0b1c"
            stroke="#f59e0b66"
            stroke-dasharray="4 3"
          />

          <!-- Act I / Act II Timeskip Vault divider -->
          <line
            x1={(xTri(act1Stops.length - 1) + xTri(act1Stops.length)) / 2}
            y1={padT - 12}
            x2={(xTri(act1Stops.length - 1) + xTri(act1Stops.length)) / 2}
            y2={padT + plotH}
            stroke="var(--violet-border)"
            stroke-width="1.5"
            stroke-dasharray="4 3"
          />
          <!-- Act II / Act III Johto Vault Reunion divider -->
          <line
            x1={(xTri(act1Stops.length + johtoStart - 1) + xTri(act1Stops.length + johtoStart)) / 2}
            y1={padT - 12}
            x2={(xTri(act1Stops.length + johtoStart - 1) + xTri(act1Stops.length + johtoStart)) / 2}
            y2={padT + plotH}
            stroke="var(--muted-foreground)"
            stroke-dasharray="4 4"
          />

          <text x={xTri(4.5)} y="16" text-anchor="middle" fill="var(--violet-fg)" font-size="10.5" font-weight="700">
            ACT I · BW1 (15 → 58)
          </text>
          <text
            x={xTri(14.5)}
            y="16"
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10.5"
            font-weight="700"
          >
            ACT II · BW2 (13 → 62)
          </text>
          <text
            x={xTri(24)}
            y="16"
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10.5"
            font-weight="700"
          >
            ACT III · JOHTO (66 → 95)
          </text>

          <path d={act1TriArea} fill="#7c3aed18" />
          <path d={act1TriPath} fill="none" stroke="var(--violet-border)" stroke-width="2.5" stroke-linejoin="round" />
          <path d={act23TriArea} fill="#0ea5e918" />
          <path d={act23TriPath} fill="none" stroke="#0ea5e9" stroke-width="2.5" stroke-linejoin="round" />

          {#each trilogyStops as s, i (`${s.region}-${s.name}`)}
            {@const cx = xTri(i)}
            {@const cy = yLevel(s.cap)}
            {@const isAct1 = i < act1Stops.length}
            <circle
              {cx}
              {cy}
              r={s.pinnacle ? 4.5 : 3}
              fill={isAct1 ? 'var(--violet-border)' : s.dynamic ? '#f59e0b' : s.pinnacle ? '#fbbf24' : '#0ea5e9'}
              stroke="var(--card)"
              stroke-width="1.25"
            />
            {#if triLabeled.has(i)}
              <text
                x={cx}
                y={cy - 9}
                text-anchor="middle"
                fill="var(--foreground)"
                font-size="10"
                font-weight="700"
                font-family="var(--font-mono)"
              >
                {s.cap}
              </text>
              <text
                x={cx}
                y={padT + plotH + 18}
                text-anchor="middle"
                fill="var(--muted-foreground)"
                font-size="9.5"
                font-weight="600"
              >
                {s.name === 'N & Ghetsis' ? 'N / Gh.' : s.name}
              </text>
            {/if}
          {/each}

          <g transform="translate({padL}, {chartH - 12})" font-size="10.5" font-weight="650">
            <line x1="0" y1="-4" x2="18" y2="-4" stroke="var(--violet-border)" stroke-width="2.5" />
            <text x="24" y="0" fill="var(--foreground)">Act I (BW1 · 8 Badges + N/Ghetsis)</text>
            <line x1="252" y1="-4" x2="270" y2="-4" stroke="#0ea5e9" stroke-width="2.5" />
            <text x="276" y="0" fill="var(--foreground)">Acts II &amp; III (BW2 + Johto Vault Reunion)</text>
          </g>
        </svg>
      {/if}
    </div>

    <figcaption class="grid border-t border-border bg-[var(--background)]/55 px-4 py-3 sm:px-5">
      {#each tabs as tab, i (tab.key)}
        <span class={['col-start-1 row-start-1', activeTab !== i && 'invisible']} aria-hidden={activeTab !== i}>
          {tab.caption}
        </span>
      {/each}
    </figcaption>
  </figure>

  <DividedGrid class="md:grid-cols-3">
    {#each modes as mode, i (mode.name)}
      <div class="flex flex-col gap-2 bg-card p-4 sm:p-5">
        <div class="flex items-center justify-between gap-2">
          <span class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground tabular-nums">
            {String(i + 1).padStart(2, '0')}
          </span>
          <span aria-hidden="true" class={[mode.icon, 'size-4 shrink-0']}></span>
        </div>
        <h3 class="text-foreground">{mode.name}</h3>
        <p class="text-[13.5px] leading-relaxed text-muted-foreground">{mode.rules}</p>
      </div>
    {/each}
  </DividedGrid>
</section>
