# Licensing review and creator checklist

Reviewed revision `8af623c2` on 2026-12-20. Check off each creator once the
maintainer confirms approval. Record the exact scope in the
[permissions register](../../PERMISSIONS.md) and keep private correspondence
out of Git.

## Creator checklist

The [manifest](../../patches/nds/manifest.json) identifies six patch inputs. All six SHA-256 values, extracted blob hashes and all three submodule commits matched the checkout. No general license covering the intended adaptations and redistribution was evident in the reviewed patch materials. Deluxe Edition and the Community Guide are tracked separately.

- [x] **[magickappy](https://github.com/magickappy/boundless-black-2/tree/348454c436257fcbf6416c04489d905f37672d3f) — Base v1.1.0.** The maintainer confirmed community use through the community-made section of magickappy’s Discord. magickappy has not endorsed this project.
- [x] **[Background_Border_33](https://www.reddit.com/user/Background_Border_33/) — Overworld Encounters v1.0.9.** The maintainer confirmed approval for his contributions on 2026-12-21. The [sharing post](https://www.reddit.com/r/PkmnBoundlessBlack2/comments/1y8s7gt/romhack_author_gave_me_the_ok_to_share_the/) leaves Overworld Encounters authorship unclear. Verify who can authorize BPS hosting, publishing extracted AL[6] and AL[7], hook relocation, modifications, native adaptation and combined releases. Request editable source and build instructions.
- [x] **[mymicrowaveisdry-web](https://github.com/mymicrowaveisdry-web/boundless-black2-patch-collection/tree/0f1ea5c2a2ec7818b96575887de6c7d0e53ce6b0) — Extra Patch Collection v1.1.0-r30.1.** The maintainer [confirmed project approval](../../PERMISSIONS.md#mymicrowaveisdry-web-sign-off) on 2026-12-21. Verify whether Skeli's CFRU type icons survive in the output and who can authorize them. The upstream README associates Showdown moveset data with archived patches.
- [x] **[Background_Border_33 and rep0mancer](https://github.com/rep0mancer/boundless-black-2-graf-keks-definitive-edition/tree/854d79b73d128277d5fd547ccb71130e0a32779c) — Definitive Edition v1.1.0.5.** On 2026-12-21, the maintainer confirmed that approval covers both contributors’ work on Vol. II moves, handlers, animations, learnsets, egg moves and TM195–199. Ask which material was copied from the credited Radical Red and other sources, and which was consulted only.
- [x] **[teezgo](https://github.com/teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary/tree/3d7411471e63aebc0110419b9aa54d32336dcf58) — OST V26.** On 2026-12-25, the maintainer confirmed teezgo’s approval for the project’s integration of OST V26 (extraction from the HTML, changes to tables, repacking, playback, deltas and clips). Obtain a track list naming composers, arrangers, performers and recording owners, and track clearance separately for each use; the patch author’s integration work cannot settle every music right.
- [x] **teezgo — Battle Transitions V28.** On 2026-12-25, the maintainer confirmed teezgo’s approval for integrating Battle Transitions V28 (extraction of the 125 `a/1/1/6[310..434]` cut-in assets and sparse `OV 36` / `OV 146` diffs from `BB2_Transitions_V28.html`, excluding demo videos, plus the native New 3DS widescreen port). Underlying game-asset rights remain separate.
- [x] **CharizardMT — Deluxe Edition.** The maintainer confirmed approval for the project’s use of the [130 dialogue and tournament edits](../../data/nds/deluxe_dialogue_polish.json), [text fixes](../../tools/nds/build_patch.py) and [jukebox catalog](../../shared/jukebox_catalog.h). Audio rights remain separate.

### Guide and distribution

- [x] **[B4Ya](https://github.com/B4Yaa/boundless-black-2#sources-and-credits) — Community Guide.** The maintainer confirmed B4Ya’s approval. Retain the [BB2-LiveSync MIT notice](../../LICENSES/BB2-LiveSync.txt) for copied code.
- [ ] **Base patch distribution.** Document the terms for hosting the original xdelta, combined deltas, native ports and Guide reuse.

## Repository layout

The [root license](../../LICENSE) matches the GPLv3 text in all three pinned
native upstreams. [NOTICE.md](../../NOTICE.md) describes its scope and points to
adjacent licenses and [shared notices](../../LICENSES/). Record decisions in
[PERMISSIONS.md](../../PERMISSIONS.md). The [release instructions](00_development.md#checks-before-publication)
cover packaging and source access.

Confirm the exact version grant before adding SPDX identifiers. Existing
contributors may have different terms. This review does not relicense their work.

## Software and release checks

- [ ] **Native and shared software.** The pinned [pokebw2](https://github.com/fuddlesworth/pokebw2), [Ezequiel](https://github.com/EzequielLuppino/Black-And-White-2-3DS) and [GabeSud0](https://github.com/GabeSud0/pokeplatinum-3ds) trees declare GPLv3. Preserve their notices, modification dates and import manifests across `3ds_port/`, `builder/`, tools and patch stacks. Review copied diff context as well as fetched sources. Apply the original-code policy to project-owned work in `nds/`, `shared/`, `compat/`, web, relay, tools and tests. Keep research references separate from actual imports.
- [x] **Bundled components.** Retained xBRZ, stb_image, pycgfx and Black Ops One notices. Added MIT terms for pl_mpeg and retained attribution to Dominic Szablewski.
- [x] **Vendored lint rules.** Added the [anti-slop notice](../../web/tools/oxlint/anti-slop/LICENSE) and [T3 fork notice](../../web/tools/oxlint/t3code/LICENSE). The [comparison record](../../web/tools/oxlint/t3code/UPSTREAM.md) identifies 16 matching rules and one extra file. The nested ESLint Stylistic notice remains in place.
- [x] **Guide packaging.** Vite reports bundled JavaScript packages. The [packaging script](../../tools/release_notices.py) appends their license texts, three OFL font licenses and the Lucide and Feather notices. The MIT text for neoconfetti uses the author and terms identified in its package README.
- [ ] **Other artifacts.** Check native link maps, worker bundles, relay dependencies and actual downloadable content for additional notices at release time. Distinguish build-only utilities from redistributed libraries.
- [ ] **Source delivery.** For GPL-covered object code distributed online, offer the matching preferred source, modifications, interfaces, build and installation scripts with equivalent access at no extra charge. Include pinned dependencies as required and test reconstruction. Resolve missing source for any integrated binary-only pieces. Assess whether items are independent aggregates or one covered program. A personal, noncommercial-only or no-forks grant cannot impose those limits on GPL-covered recipients. If incompatible, exclude or replace that integration pending review.

## Evidence and limits

This review covered the tracked tree, source headers, provenance files, direct package metadata, patch inputs and selected upstream licensing records. It does not certify authorship, review private agreements, clear every asset or inspect every transitive dependency and deployed artifact. The tracked [patcher manifest](../../web/public/patcher/manifest.json) has no releases at this revision.

For the U.S. legal framework see [GPLv3 §§1, 4–6, 10 and 14](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/appendix_gpl.html), [GitHub's guidance on unlicensed public repositories](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository), and the U.S. Copyright Office on [preexisting material](https://www.copyright.gov/eco/help-limitation.html) and [musical works and recordings](https://www.copyright.gov/music-modernization/sound-recordings-vs-musical-works.pdf). This is engineering guidance for legal review.
