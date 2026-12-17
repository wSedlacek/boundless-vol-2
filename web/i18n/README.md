# Guide and companion localization

From the repository root, unpack the same snapshot that Pages uses. Repeat the unpack after updating the snapshot.

```sh
python3 tools/guide/export_web_data.py --unpack --web web
cd web
bun install --frozen-lockfile
bun run i18n:test
bun run i18n:check
```

The **Translation completeness** job runs on pull requests and merge groups without credentials. Select that check in the repository ruleset to require it for merging.

## Read a failure

Run `bun run i18n:extract` to write the full report to `i18n/work/inventory.json`. The check writes the same report and exits unsuccessfully on regressions. Look up the printed key to see its English source, locations, effective targets and per-language status.

- `dict/` keys live in `src/lib/i18n.ts`. Call `t()` for dialogs, notifications and other messages outside the DOM. The scanner checks literal keys and common direct calls.
- `phrases/` keys live in `src/lib/i18n-dict.ts`. These phrases and structured patterns take precedence over the static packs.
- `text/` keys identify normalized English DOM strings by SHA-256. Edit the matching English key in `public/i18n/{fr,it,es,ja}.json` unless the inventory lists a built-in translation. A new source gets a new ID. Shared strings use one translation per locale. Use distinct keyed messages for ambiguous meanings.

Section hashes group the extracted sources by stable guide ID or application file. They ignore line numbers, order and formatting. The check enforces reviews at the individual string level so that editing one paragraph does not invalidate an entire chapter. It checks exact phrase, pattern and normalized pack matches conservatively. Partial compound fallbacks, computed keys, arbitrary dynamic strings and text outside the exported guide can escape analysis or require manual inspection.

`legacy.json` freezes the initial inventory with **unknown** provenance. Never regenerate it to pass a PR. Rows contain a location fingerprint, the English hash for non-text IDs, then target fingerprints in FR, IT, ES, JA order. Fingerprints use the first 128 bits of SHA-256 and a dash represents absence. Unchanged legacy gaps and defects remain debt. They are excluded from the blocking checks. Identical and unusually long matches are counted for review.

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
