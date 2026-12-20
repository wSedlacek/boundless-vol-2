# Redux guide translation follow-up

The updated campaign includes automated French, Italian, Spanish and Japanese
drafts. They still need bilingual review. The [localization workflow](README.md)
explains how to record each review and how to run the stricter audit gate.

The route and methodology update adds 2,473 language entries to this queue,
including existing terms used in new contexts. The drafts combine local Argos
translations, templates and manual edits. Automated checks cover protected
tokens, game terms and repeated text. Long explanations and ambiguous fragments
are flagged for review. Check the advice against the English team, especially
when a switch, immunity or held item changes the recommended move.

The walkthrough reorder and mobile Pokédex update changed 3,959 language
entries, mostly existing strings used in different chapters. The new batch
uses the existing catalogs, localized templates and GPT-6.3 Astra drafts.
Apple Foundation Models screened groups of source and target pairs. Groups
without a verdict, previously flagged entries and long passages still need
individual review. Pay particular attention to floor names, directions after
Alder’s house and the Lake of Rage encounter at Lv 74.

The inline icon fix also updates 307 translations, including 111 missing
catalog entries, the Aspertia Lookout introduction and 43 event headings.
GPT-6.3 Astra drafted the changes and Apple Foundation Models screened them
in groups. Check localized place names, Mega Stones and the text on each
side of the map pin in Hugh’s first battle.

The Law 8z learnset audit, unified difficulty cap table, Law 25 trainer curve,
and TR3D IV/EV rebalance update 23,108 catalog/scope entries across all four
locales—overwhelmingly deterministic stat tooltips, IV/EV/BST strips, trainer
summaries, and unified cap-banner strings plus 92 updated boss/walkthrough copy
entries. Existing pack terms and templates fill the structured entries; new
prose drafts await bilingual review alongside the rest of `automated.json`.

1. Run `bun run i18n:check` from `web` after unpacking the current guide.
2. Open `i18n/work/audit.json` and filter by language and chapter. Start with
   sensitive messages and flagged drafts. Check unchanged names against the
   game, especially locations, moves and abilities.
3. Read boss preparation and encounter advice in the rendered guide. Several
   sentences combine translated fragments with Pokémon and move links. Verify
   word order, level caps, costs and quantities in context.
4. Record bilingual decisions and rerun `bun run i18n:test` and
   `bun run i18n:check --require-audit`. Keep the legacy baseline separate.
