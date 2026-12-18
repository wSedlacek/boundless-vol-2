# Guide performance

Run `bun run bench` from the web directory for CPU measurements. Run `bun run bench:browser` with Chromium installed for the production interaction suite. Both use Vitest. Keep them separate to avoid competing for CPU.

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
