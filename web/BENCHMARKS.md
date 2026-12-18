# Guide performance

Run `bun run bench` from the web directory for CPU measurements. Run `bun run bench:browser` with Chromium installed for the production interaction suite. Both use Vitest. Keep them separate to avoid competing for CPU.

## Language switching

Run `bun run bench:language` locally. The benchmark opens the guide menu in three fresh pages per browser and waits for all four translation downloads plus 600 ms of menu time. It selects French, Spanish, Italian and Japanese twice, then restores English. The first and repeat medians each cover 12 samples per browser. Chromium uses a 1280 px viewport and WebKit uses 390 px.

The handler timing covers the synchronous selection work. The next-frame timing includes browser work up to the following animation frame. Neither timing includes the network download, physical display latency or background translation of distant chapters. The benchmark also checks the heading after each switch, text and title attributes inserted after selection, and restoration of a chapter below the fold.

## Pokédex scrolling

Run `bun run bench:dex` locally. Chromium at 1280 px and WebKit at 390 px scroll for 60 frames, then jump to the end of the rendered grid. The probe counts direct layout reads on the load-more element, reports the 95th percentile frame gap, and times the first frame with more cards in the DOM. Compare the number of cards appended alongside the latency. Narrow screens request smaller batches. The frame timing measures browser callbacks and does not include display hardware latency.

## Local navigation benchmarks

Run `bun run bench:navigation` from `web/` with the generated guide data and Playwright Chromium installed. It builds the production site and starts a temporary local preview. For a focused run against an existing build, use `WIDTHS=390,869 node scripts/navigation-bench.mjs /tools/profile /tools/sync /dex '/#ch-9' '/#zone-326'`. Keep the machine idle and repeat the same sequence when comparing changes. The benchmark refuses to run in CI. The separate navigation audit still checks correctness in CI.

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

Run `bun run bench:scroll` in `web/` with Playwright Chromium installed. To reuse the production build, run `RUNS=5 WIDTHS=390,1440 node scripts/scroll-bench.mjs`. This local-only test starts each sample in a fresh browser context with service workers blocked. It uses a 900px viewport height and real mouse input. A narrow viewport still uses desktop hardware and wheel events.

Each run clicks the second milestone after Intro, jumps from Castelia (chapter 3) to Giant Chasm (chapter 9), clicks the bare track halfway to the next marker, and sends four rapid wheel events from the top. The wheel distance uses the initial chapter position plus 4,400px to allow for expanding estimates. The test requires the destination chapter to reach the viewport with visible blocks mounted, skeletons gone and images loaded. It observes another 600ms for late changes.

The console shows medians. `reports/scroll.json` preserves individual runs, including the longest animation-frame interval, counts above 33.3ms and 50ms, time from first input to movement and readiness, time remaining after final input and final observed scroll, landing drift and raw layout shifts including recent input. Frame gaps measure main-thread stalls and can include observer work. They do not directly count dropped compositor frames. Readiness is a DOM measurement, so it can precede actual presentation.

### Distant milestone clicks

Run `MILESTONE_ONLY=1 BROWSER=webkit WIDTHS=1280 HEIGHT=1176 RUNS=3 bun run bench:scroll` to include the first map in the landing viewport. Use `BROWSER=chromium` for Chromium. Each run starts at chapter 3. At widths of 768px and up the pointer rests on the destination for 180ms before clicking. Narrow runs click immediately. The saved `reports/milestone-<browser>.json` includes the viewport size and individual timings.

- `clickToBannerMs` measures when the destination heading enters the viewport.
- `clickToReadyMs` requires the visible blocks and images to be ready.
- `clickToNextFrameMs` measures the following animation frame. It includes work that can hold up painting after the DOM is ready. It is a proxy for presentation time.
- `shift` is null when the browser lacks the Layout Instability API. Both engines measure pixel drift for 600ms after arrival.

## Fast-scroll paint coverage

Run `bun run bench:fling` locally with Playwright Chromium and WebKit, Playwright’s video recorder and the `ffmpeg` executable installed. Each dark-mode run opens chapter 5 at 1280×1100 or 390×844 and sends 40 wheel events of 1,800 CSS pixels in each direction. The test checks travel in both directions. It saves the recordings and per-frame measurements under `reports/fling/`. It exits with an error if it detects blank frames and refuses to run in CI.

A small white corner marker identifies the gesture and the following 900 ms in the recording. Analysis runs after capture. It samples the center 80% of the width from 25% to 95% of the viewport height, excluding the marker, track, header and edge controls. On a 200×160 grayscale frame, fewer than six sampled rows with a horizontal brightness range of at least 12 counts as blank. The low-detail metric uses a range of 55 instead and includes blank frames. It helps flag long stretches of placeholders even if the screen never goes black.

Compare the longest consecutive blank interval, total blank time and low-detail time against the sample count. Each sample represents 40 ms. A recording can miss shorter flashes, and a sparse page can look blank to the detector. Review the video at the flagged timestamps before drawing conclusions. Browser load affects wheel delivery and run duration.

## First modal open

Run `bun run bench:modal` from `web/` with Playwright Chromium and WebKit installed. To repeat the recorded long scroll against an existing production build, run `ENGINE=webkit RUNS=3 node scripts/modal-bench.mjs scrolled`. Use `BENCH_DIST` to compare a saved build. This benchmark runs locally only.

Each sample opens a fresh browser context with service workers blocked. By default the page has 500 ms to warm up and data requests incur 80 ms of extra latency. Set `DWELL=0 DATA_DELAY=0` to open immediately without added latency. Chromium uses a 1280 px viewport and WebKit uses 390 px. These are desktop engines.

The script reports median milliseconds from activation to the first visible panel, the first frame with the expected content and the largest frame interval through the following frame. It lists data requests started after activation in the first sample. Frame sampling approximates visibility and excludes input dispatch and the end of the animation. The card cases click the actual controls. Most other cases call the guide’s open functions with fixed examples. The profile uses a local fixture and the scanner exercises camera unavailability.
