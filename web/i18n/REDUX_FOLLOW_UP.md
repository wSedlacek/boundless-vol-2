# Redux guide translation follow-up

Open. The regenerated campaign guide has 1,223 affected English strings
across four locales. The localization check reports 4,892 findings and will
continue to fail on subsequent changes until these are resolved.

| Locale | Missing or blank | Review absent or stale | Protected token mismatch |
| --- | ---: | ---: | ---: |
| French | 895 | 316 | 12 |
| Italian | 968 | 253 | 2 |
| Spanish | 949 | 264 | 10 |
| Japanese | 825 | 393 | 5 |
| Total | 3,637 | 1,226 | 29 |

- [ ] Fix the 29 mismatches first. Verify level ranges, quantities and stats against the English guide.
- [ ] Translate missing entries, starting with boss preparation and encounter information. Check repeated fragments in each surrounding sentence.
- [ ] Review changed targets and newly reused strings in context. Record actual reviews using the [localization workflow](README.md).
- [ ] Unpack the committed guide and run `bun run i18n:test` and `bun run i18n:check` from `web`. Close when both pass without changing the legacy baseline.

The check writes the per-key inventory to `web/i18n/work/inventory.json`.
Filter by status and origin to split work by chapter. Counts above exclude
pre-existing legacy gaps.
