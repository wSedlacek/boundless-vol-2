# Guide performance

Run `bun run bench` from the web directory for CPU measurements. Run `bun run bench:browser` with Chromium installed for the production interaction suite. Both use Vitest. Keep them separate to avoid competing for CPU.

## Language switching

Run `bun run bench:language` locally. The benchmark opens the guide menu in three fresh pages per browser and waits for all four translation downloads plus 600 ms of menu time. It selects French, Spanish, Italian and Japanese twice, then restores English. The first and repeat medians each cover 12 samples per browser. Chromium uses a 1280 px viewport and WebKit uses 390 px.

The handler timing covers the synchronous selection work. The next-frame timing includes browser work up to the following animation frame. Neither timing includes the network download, physical display latency or background translation of distant chapters. The benchmark also checks the heading after each switch, text and title attributes inserted after selection, and restoration of a chapter below the fold.

## Pokédex scrolling

Run `bun run bench:dex` locally. Chromium at 1280 px and WebKit at 390 px scroll for 60 frames, then jump to the end of the rendered grid. The probe counts direct layout reads on the load-more element, reports the 95th percentile frame gap, and times the first frame with more cards in the DOM. Compare the number of cards appended alongside the latency. Narrow screens request smaller batches. The frame timing measures browser callbacks and does not include display hardware latency.

## Local navigation benchmarks

Run `bun run bench:navigation` from `web/` with the generated guide data and Playwright Chromium installed. It builds the production site and starts a temporary local preview. For a focused run against an existing build, use `WIDTHS=390,869 bun scripts/navigation-bench.ts /tools/profile /tools/sync /dex '/guide/vol2/ch-9' '/guide/vol2/ch-4#zone-326'`. Keep the machine idle and repeat the same sequence when comparing changes. The benchmark refuses to run in CI. The separate navigation audit still checks correctness in CI.

The default run visits every static page plus chapter, zone and boss links at 390 and 1440 CSS pixels wide. Soft navigation uses the app’s route handler in one document, so the preceding page and its cache matter. Hard navigation starts a new document with the HTTP cache disabled. Both modes block service workers and use a 900-pixel viewport height. These are local Chromium viewport tests, not device or network simulations.

The console summarizes the distribution across destinations. The file `reports/navigation.json` contains one sample per route, width and mode.

- **Stability** includes the maximum CLS session window per navigation, the sum of all shifts including recent input, affected elements with before/after coordinates, and vertical drift after a deep link first appears. Any recorded shift or more than one pixel of landing drift fails the run.
- **Responsiveness** includes the first visible app frame, the first ready frame followed by 800 ms without visible loading placeholders, the largest frame gap, long tasks and the sum of task time beyond 50 ms per task. A destination that never settles fails after 15 seconds.
- **Loading** includes request counts and browser-reported transfer bytes, plus first contentful paint and the latest largest contentful paint candidate for document loads. Cached or cross-origin resources may report zero bytes. Timing and byte counts have no pass/fail threshold.

## Results

The baseline is commit `3066e3e`. Both builds used the same generated guide data and benchmark fixtures, on the same arm64 Mac with Node 24.22.3, Bun 1.4.5 and Vitest 5.1.2. Each number is the median of three runs’ mean latencies. Speedup divides the baseline time by the new time. Small differences can be noise. These timings are local measurements and are unsuitable as hard CI limits.

### CPU workloads

Times are in microseconds per **batch**, after warmup. Fresh indexing builds all 4,883 entries each time. Typing runs eight different queries. Category switching reuses the last ranking for the same query. Map lookups, translations and HTML templates use warm caches. The placeholder tests render 100 sections and 50 groups of four route cards. Icon substitution processes five copies of the header. Nature lookup covers 250 names.

| Workload                           | Before (µs) | After (µs) |   Speedup |
| ---------------------------------- | ----------: | ---------: | --------: |
| dex / filter 1372 forms            |       85.12 |      83.17 |     1.02× |
| search / fresh index               |   18,741.30 |  18,163.28 |     1.03× |
| search / typing and typo           |   60,586.38 |  12,413.25 |     4.88× |
| search / category change           |   15,706.08 |       5.44 | 2,885.02× |
| search / highlight 48              |       55.18 |      15.85 |     3.48× |
| atlas / dense mobile layout        |       50.97 |      21.68 |     2.35× |
| atlas / 100 locations              |   17,856.34 |     299.58 |    59.60× |
| guide / section placeholders       |       28.16 |       4.08 |     6.91× |
| guide / four route cards           |       17.50 |       3.45 |     5.08× |
| guide / icon substitution          |      254.92 |     234.42 |     1.09× |
| guide / escape 500 titles          |      109.61 |      22.89 |     4.79× |
| guide / 500 move icons             |      442.98 |      33.98 |    13.04× |
| routing / 100 anchors              |       38.26 |       6.09 |     6.28× |
| calculator / nature lookup         |      233.45 |       4.13 |    56.47× |
| boxes / sort 1200 by IV            |      338.08 |     175.63 |     1.93× |
| save / living dex catalog          |       68.28 |      11.23 |     6.08× |
| save / CRC 1 MiB                   |   70,177.78 |   3,070.00 |    22.86× |
| patcher / 1 MiB in 4 KiB reads     |       32.99 |      33.77 |     0.98× |
| patcher / decode 2048 instructions |      548.14 |      38.61 |    14.20× |
| i18n / register French             |   24,174.12 |  22,139.32 |     1.09× |
| i18n / 500 terms                   |      462.52 |      25.28 |    18.30× |

Seven of 21 CPU workloads reached 10×. The largest gain comes from avoiding a repeat search when changing categories. Vitest module instrumentation can exaggerate the cost of imported functions inside tight loops, especially the former per-byte checksum checks. The patch fixture stresses short ADD instructions. Copying a MiB through the unchanged source reader is effectively flat. Neither workload measures a full ROM patch.

### Chromium interactions

Times are in milliseconds per batch. Both widths use a 900px-high viewport on the same desktop computer. External requests and service workers are blocked. Guide load measures repeated navigation through the cover, track and font readiness. Scrolling moves down and back over 12 animation frames, so 200 ms is the expected duration at 60 Hz. Search measures two successive input changes through visible matching results with the dialog open. These measurements include automation overhead and exclude physical mobile hardware, first-time asset downloads and background memory pressure.

| Workload                           | Before (ms) | After (ms) | Speedup |
| ---------------------------------- | ----------: | ---------: | ------: |
| 390px / load guide                 |      301.69 |     253.92 |   1.19× |
| 390px / scroll 12 frames           |      200.27 |     199.97 |   1.00× |
| 390px / search results round trip  |       46.82 |      33.95 |   1.38× |
| 1440px / load guide                |      333.31 |     330.60 |   1.01× |
| 1440px / scroll 12 frames          |      211.31 |     199.97 |   1.06× |
| 1440px / search results round trip |       27.57 |      20.76 |   1.33× |

## Local scroll benchmarks

Run `bun run bench:scroll` in `web/` with Playwright Chromium installed. To reuse the production build, run `RUNS=5 WIDTHS=390,1440 bun scripts/scroll-bench.ts`. This local-only test starts each sample in a fresh browser context with service workers blocked. It uses a 900px viewport height and real mouse input. A narrow viewport still uses desktop hardware and wheel events.

Safari uses one page per milestone. Run `bun run build && bun scripts/milestone-pages.ts` to verify every page, history, and cold links in WebKit and continuous layout in Chromium. In WebKit the wheel test starts on chapter 2, burst gestures follow milestone clicks, and the scrub and traversal tests use chapter 10, the longest page. The delayed chapter test reverses the page selection while the request is pending.

Each run clicks the second milestone after Intro, jumps from Castelia (chapter 3) to Giant Chasm (chapter 9), clicks the bare track halfway to the next marker, and sends four rapid wheel events from the top. The wheel distance uses the initial chapter position plus 4,400px to allow for expanding estimates. The test requires the destination chapter to reach the viewport with visible blocks mounted, skeletons gone and images loaded. It observes another 600ms for late changes.

The console shows medians. `reports/scroll.json` preserves individual runs, including the longest animation-frame interval, counts above 33.3ms and 50ms, time from first input to movement and readiness, time remaining after final input and final observed scroll, landing drift and raw layout shifts including recent input. Frame gaps measure main-thread stalls and can include observer work. They do not directly count dropped compositor frames. Readiness is a DOM measurement, so it can precede actual presentation.

### Distant milestone clicks

Run `JUMP_PAIR=1 BROWSER=webkit bun run bench:scroll` to measure the jump from the cover to Chapter 8 and the return from Chapter 8 to Chapter 5. Each direction starts in a fresh context at 1280×1613. The pointer rests on the marker for 180 ms before the click. The timings exclude this preparation period.

Run `MILESTONE_ONLY=1 BROWSER=webkit WIDTHS=1280 HEIGHT=1176 RUNS=3 bun run bench:scroll` to include the first map in the landing viewport. Use `BROWSER=chromium` for Chromium. Each run starts at chapter 3. At widths of 768px and up the pointer rests on the destination for 180ms before clicking. Narrow runs click immediately. The saved `reports/milestone-<browser>.json` includes the viewport size and individual timings.

- `clickToBannerMs` measures when the destination heading enters the viewport.
- `clickToReadyMs` requires the visible blocks and images to be ready.
- `clickToNextFrameMs` measures the following animation frame. It includes work that can hold up painting after the DOM is ready. It is a proxy for presentation time.
- `shift` is null when the browser lacks the Layout Instability API. Both engines measure pixel drift for 600ms after arrival.

## Guide layout measurements

Run `bun run measure:guide` after exporting new walkthrough content or changing card layout. This builds the app and uses Playwright Chromium to measure one full chapter at a time at 1280px and 390px. The next build and the dev server use `src/lib/guide-heights.json`. Each entry is keyed by the hashed chapter URL. Each width has the chapter height followed by the block heights in numeric ID order. A changed URL falls back to the exporter’s estimates until measured again. The browser uses live measurements when recycling mounted cards.

## Fast-scroll paint coverage

Run `bun run bench:fling` locally with Playwright Chromium and WebKit, Playwright’s video recorder and the `ffmpeg` executable installed. Each dark-mode run opens chapter 5 at 1280×1100 or 390×844 and sends 40 wheel events of 1,800 CSS pixels in each direction. A third run at 1280×1613 sends 105 smaller wheel events of 550 CSS pixels in each direction. The test checks travel in both directions. It saves the recordings and per-frame measurements under `reports/fling/`. It fails on any detected partial frame, full fallback, blank frame or continuous second of low detail and refuses to run in CI.

Run `bun scripts/traverse-guide.ts` after building to drive the entire walkthrough in 500 ms. It reports animation callbacks, missing live cards, pending visible maps and the number of blocks retained at the end. This diagnostic deliberately exits nonzero below 60 moving samples or on missing content. Headless browsers can cap the refresh rate. Use the recorded fling tests separately to catch compositor gaps.

Run `ORDINARY=1 bun run bench:fling` to scroll up from chapter 8 and back down at 1280×1613. Each direction uses 90 wheel events of 220 CSS pixels. Safari may apply the first wheel sample once before handing the gesture to the browser. The run rejects interception of subsequent ordinary samples within 400 ms, verifies travel in both directions, and checks edge coverage in `reports/fling-ordinary/`.

Run `SCRUB=1 bun run bench:fling` for a 1280×1613 display at 2× pixel density. The test holds back chapter 11, reverses direction, and checks that the late response leaves the new destination alone. It then records accelerating and reversing gestures through chapters 5–7 and checks the center and both edges in `reports/fling-scrub/`.

Run `ARTWORK=1 bun run bench:fling` separately to sample visible images on each moving animation frame of the same gesture. It counts unhydrated sprites, pending maps and unfinished images even when the card around them is fully painted. These extra layout reads affect timing. Results go to `reports/fling-artwork/`.

Run `BURST=1 bun run bench:fling` for the two fast gestures from chapter 3 through Route 4 to Chargestone Cave at 1280×1613. Each gesture uses five wheel steps. The test checks both destinations and records the entire gesture in `reports/fling-burst/`.

A white corner marker identifies the gesture and the following 900 ms. Only the benchmark tints the page background in WebKit or the fixed backdrop in Chromium magenta and unmounted slots green. The pending slot pattern remains in place. Magenta means the scrolling surface failed to cover the backdrop at capture time. Green means the browser painted a pending guide slot.

After capture, the detector samples 200×160 RGB frames between the measured header and bottom navigation across the full guide width. It checks the left 10%, center and right 10% independently. A run of at least three tinted pixels on four consecutive rows in a lane counts as a gap. Each frame records its video timestamp, affected lanes, vertical ranges in sample rows (end exclusive), and approximate percentages for each tint. Coverage of at least 95% counts as a full fallback.

For the separate contrast check, fewer than six rows with a horizontal brightness range of 12 counts as blank if no fallback was detected. Low detail uses a range of 55. Each sample represents 40 ms. Shorter flashes can escape capture, and bright artwork can resemble the diagnostic colors. Check the recording at the reported timestamps. Browser load affects wheel delivery and run duration.

## Encounter modal round trip

Run `bun scripts/modal-bench.ts encounters` after building. Both engines use a 1280×1613 dark guide at Chapter 13. Each run hovers the Armarouge and Espeon encounter rows for 250 ms each, activates them and clicks the close button. This case uses local data without an artificial delay. Timings exclude hover and measure from DOM click to the first animation frame with the sprite and settled panel, then from close click to the first frame with the dialog closed and scroll unlocked. These are frame callbacks, not display presentation times. The test also checks scroll position, keyboard focus, tracker shortcut synchronization, Escape and backdrop dismissal. Set `BENCH_DIST` to repeat against an earlier build.

## First modal open

Run `bun run bench:modal` from `web/` with Playwright Chromium and WebKit installed. To repeat the recorded long scroll against an existing production build, run `ENGINE=webkit RUNS=3 bun scripts/modal-bench.ts scrolled`. Use `BENCH_DIST` to compare a saved build. This benchmark runs locally only.

Each sample opens a fresh browser context with service workers blocked. By default the page has 500 ms to warm up and data requests incur 80 ms of extra latency. Set `DWELL=0 DATA_DELAY=0` to open immediately without added latency. Chromium uses a 1280 px viewport and WebKit uses 390 px. These are desktop engines.

The script reports median milliseconds from activation to the first visible panel, the first frame with the expected content and the largest frame interval through the following frame. It lists data requests started after activation in the first sample. Frame sampling approximates visibility and excludes input dispatch and the end of the animation. The card cases click the actual controls. Most other cases call the guide’s open functions with fixed examples. The profile uses a local fixture and the scanner exercises camera unavailability.

Run `RUNS=3 bun scripts/modal-bench.ts static trainerPokemon move` to check first opens from the walkthrough. Compare `requests` with `DWELL=0` to distinguish time spent waiting for data from time spent rendering the dialog. The guide warms the Pokédex, trainer teams, tutors and held items during idle time, after the sprite pack has loaded, unless the browser reports Data Saver, a 2G or 3G connection, or at most 4 GB of device memory. Only wider screens also preload distant walkthrough text.
