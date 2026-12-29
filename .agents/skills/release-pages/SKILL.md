---
name: release-pages
description: Prepare, verify, or publish a synchronized Boundless Black 2 Strategy Guide and browser patch release on GitHub Pages. Use for release cuts and stale Pages receipts. Use build-and-verify for standalone ROMs or desktop patches.
---

# Release the guide and patches together

Read the [release runbook](../../../docs/operations/00_development.md#publish-the-guide-and-browser-patches-together), including the checks before publication. Work from the repository root. Publishing a GitHub Release triggers the production Pages workflow. Respect the requested scope for preparing, opening a PR, merging and publishing.

## Prepare locally

1. Fetch `origin/main`, check `git status --short --branch`, and start at the current tip of `origin/main`. Preserve unrelated changes. If the guide snapshot needs regeneration, finish and commit that work first. CI uses the tracked snapshot.
2. Check the local NDS and New 3DS toolchains and ROM discovery with `make doctor`. Include clean Pokémon Black for Unwritten as well as the Black 2 and Boundless inputs. Clear local overrides. Never upload ROMs or private build inputs.
3. Run `make release-pages`. It runs the desktop release, builds Vol. I NDS and CIA patches and a 3DS-only Unwritten patch, then round-trip verifies them. Keep Unwritten under `build/release/unwritten/` while it is marked “Coming soon”. Only its digest belongs in the receipt. A failed build blocks the release.

### macOS toolchain check

The Makefile and `make doctor` probe LLVM and can skip broken Swiftly shims. If discovery still fails, verify `ld.lld`, `llvm-objcopy` and `llvm-nm` with `--version` in a single installed toolchain. Scope overrides to the release command so Xcode remains available for Swift scripts. For example, with the standalone Swift toolchain installed, use the following.

```sh
llvm_dir="$HOME/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin"
ARM_LD="$llvm_dir/ld.lld" ARM_OBJCOPY="$llvm_dir/llvm-objcopy" LLVM_NM="$llvm_dir/llvm-nm" make release-pages
```

## Verify the candidate

Run these checks on the same revision. Check that the archive contains only the receipt, manifest and hashed Vol. I chunks for NDS and New 3DS. Keep generated files out of Git. If the receipt is stale, rebuild from the intended clean revision.

```sh
make guide-pages
python3 tools/pages_release.py
unzip -l build/release/patcher.zip
git status --short
```

## Generate the changelog from merged PRs

Choose a fresh release tag starting with `v` and set `TAG` in the shell. Preview GitHub’s generated notes for this exact commit. Use the same repository and account as the publication command.

```sh
gh api repos/{owner}/{repo}/releases/generate-notes \
  -f tag_name="$TAG" -f target_commitish="$(git rev-parse HEAD)" --jq .body
```

Compare the linked merged PRs with the changes since the previous published release. For the first release, review the available history. Check that player-facing fixes, save compatibility and installation changes are clear. Include a short summary with PR links in the handoff. Investigate missing PRs or an unexpected comparison base before publishing. For preparation only, stop here.

## Publish and confirm

For an authorized publication, run `make publish-pages TAG="$TAG"` with an authenticated maintainer GitHub CLI session. It creates the GitHub Release at the verified commit with generated PR notes, both desktop xdeltas, licenses and `patcher.zip`. Never upload the entire build directory. If upload fails, inspect any draft and tag before retrying.

Check the published assets and changelog. Follow the release-triggered CI run through all four gates and Pages deployment. Compare the live [manifest](https://unwritten.pokebw.dev/patcher/manifest.json) SHA-256 with `manifestSha256` in `build/release/pages-release.json`. Report the release URL, tag, revision and deployment result. Retry transient failures through the original run only while that release is current. A push or manual CI run cannot deploy.
