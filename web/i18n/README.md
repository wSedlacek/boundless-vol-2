# Guide and companion localization

From the repository root, unpack the same snapshot that Pages uses. Repeat the unpack after updating the snapshot.

```sh
python3 tools/guide/export_web_data.py --unpack --web web
cd web
bun install --frozen-lockfile
bun run i18n:test
bun run i18n:check
```

The **Boundless quality** CI job checks localization on every pull request to main, merge group and manual run. It needs no translation credentials.

CI also runs `bun scripts/icon-translation-audit.ts` after building the app and checking the catalogs. It opens Hugh’s first battle in Chromium, switches through all four languages and back to English, and compares icon-bearing text with the inventory after the browser replaces the icons.

## Read a failure

Run `bun run i18n:extract` to write the full report to `i18n/work/inventory.json`. The check writes the same report and exits unsuccessfully on regressions. Look up the printed key to see its English source, locations, effective targets and per-language status.

- `dict/` keys live in `src/lib/i18n.ts`. Call `t()` for dialogs, notifications and other messages outside the DOM. The scanner checks literal keys and common direct calls.
- `phrases/` keys live in `src/lib/i18n-dict.ts`. These phrases and structured patterns take precedence over the static packs.
- `text/` keys identify normalized English DOM strings by SHA-256. Edit the matching English key in `public/i18n/{fr,it,es,ja}.json` unless the inventory lists a built-in translation. A new source gets a new ID. Shared strings use one translation per locale. Use distinct keyed messages for ambiguous meanings.

Section hashes group the extracted sources by stable guide ID or application file. They ignore line numbers, order and formatting. The check enforces reviews at the individual string level so that editing one paragraph does not invalidate an entire chapter. It checks exact phrase, pattern and normalized pack matches conservatively. Partial compound fallbacks, computed keys, arbitrary dynamic strings and text outside the exported guide can escape analysis or require manual inspection.

`legacy.json` freezes the initial inventory with **unknown** provenance. Never regenerate it to pass a PR. Rows contain a location fingerprint, the English hash for non-text IDs, then target fingerprints in FR, IT, ES, JA order. Fingerprints use the first 128 bits of SHA-256 and a dash represents absence. Blank or missing translations fail even when they match the baseline. Existing nonempty legacy translations retain their original provenance. Identical and unusually long matches are counted for review.

## Audit the automated translation batch

Run `bun run i18n:check` to rebuild `i18n/work/audit.json`. Each row lists the English source, displayed translation, origin, language and key. Review sensitive messages first, then flagged drafts, unchanged names and terms, structurally checked entries and screened drafts. Use `bun run i18n:check --require-audit` to block on every pending row. This stricter mode still leaves the original legacy inventory separate.

The original batch used existing translations, recurring text templates, [PokéAPI terminology](https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv) and local Qwen3 drafts. All pending entries passed checks for protected tokens and embedded English quotations. Standalone chapter briefings are translated as dialogue. The automated check rejects English copies even when the quotation marks change. A second local model screened a subset of the drafts. A clear pass is marked `screened` and other responses are marked `flagged`. The `structural` label means no matching language evaluation is recorded. Sensitive and unchanged labels take priority over model results. None of these labels certifies accuracy.

For the Features, Credits and Methodology updates, GPT-6.3 Astra compared the four rendered catalog translations with their English sources. The checks also compared numbers and protected tokens. Revised translations, sentence fragments that depend on surrounding text and uncertain game terms are flagged for bilingual review. Matching names, paths and labels are marked unchanged. The other entries passed automated screening. None of these entries has human approval.

The default CI check accepts only the recorded batches in `automated.json` while bilingual review is pending. Each record pins its key, locale, origin scope, source, target and outcome by hash. Do not refresh these hashes to clear a failure. Changes need a fresh review. A matching human review removes the row from the queue. The original game descriptions are preserved. Some legacy gaps are JavaScript expressions picked up by extraction.

## Record bilingual review

Edit the actual translation first. After a bilingual reviewer verifies the text in context, record their identity and the exact key from the report. Repeat for each affected locale.

```sh
bun run i18n:approve es --key 'dict/nav.search' --reviewer 'reviewer-handle'
bun run i18n:check
```

Commit the changed catalog and `reviews.json` together. Source and target hashes bind each decision to the reviewed text. Reviewers should check any changes to this file and the legacy exceptions. The reviewer name is an attestation and does not authenticate the reviewer.

## Optional AI drafts

Run locally in a trusted checkout. Each request sends the selected string, nearby content, locations, relevant glossary entries and style guidance to the configured provider. Use separate Chat Completions-compatible HTTPS endpoints or distinct models. Set `I18N_TRANSLATOR_URL`, `I18N_TRANSLATOR_MODEL`, `I18N_TRANSLATOR_KEY` and the corresponding three `I18N_EVALUATOR_*` environment variables. URLs must be complete request endpoints. Keep keys out of Git.

```sh
bun run i18n:translate es --limit 5
bun run i18n:evaluate es --limit 5
bun run i18n:apply es --limit 5
bun run i18n:check
```

Generation only fills missing static entries. Add `--legacy` to include old gaps or `--key` to narrow the selection. The old Python pack command now stages drafts too. Existing translations stay untouched. Drafts and evaluator findings remain under ignored `i18n/work/<locale>/`. Remove an obsolete draft before regenerating it. The evaluator must have a different model ID. Inspect its findings before applying. Any reported error, identical output, or flagged destructive instruction needs human review. For these cases edit the pack directly and record bilingual approval. Built-in dictionaries also use manual review.

Before relying on model judgments, compare providers on the same set of UI labels, warnings, variable-heavy strings and guide passages in each locale. Have bilingual reviewers grade blinded results for omissions, additions, accuracy, terminology and fluency. Track critical and major errors separately and retain failures as regression fixtures. A passing check alone establishes no accuracy rate.
