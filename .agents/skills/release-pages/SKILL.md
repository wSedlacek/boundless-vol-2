---
name: release-pages
description: Prepare, verify, or publish a synchronized Boundless Black 2 Strategy Guide and browser patch release on GitHub Pages. Use for release cuts and stale Pages receipts. Use build-and-verify for standalone ROMs or desktop patches.
---

# Release the guide and patches together

Read the [release runbook](../../../docs/operations/00_development.md#publish-the-guide-and-browser-patches-together), including the checks before publication. Work from the repository root. A release commit reaching `main` can deploy to production. Respect the requested scope for preparing, opening a PR, merging and publishing.

## Prepare locally

1. Fetch `origin/main`, check `git status --short --branch`, and start from current committed source. Preserve unrelated changes. If the guide snapshot needs regeneration, finish and commit that work first. CI uses the tracked snapshot.
2. Check the local NDS and New 3DS toolchains and ROM discovery with `make doctor`. Include clean Pokémon Black for Unwritten as well as the Black 2 and Boundless inputs. Clear local overrides. Never upload ROMs or private build inputs.
3. Run `make release-pages`. It runs the desktop release, builds Vol. I and II NDS and CIA patches and a 3DS-only Unwritten patch, then round-trip verifies them. Keep Unwritten under `build/release/unwritten/` while it is marked “Coming soon”. Only its digest belongs in the receipt. A failed build blocks the release.

### macOS toolchain check

The Makefile and `make doctor` probe LLVM and can skip broken Swiftly shims. If discovery still fails, verify `ld.lld`, `llvm-objcopy` and `llvm-nm` with `--version` in a single installed toolchain. Scope overrides to the release command so Xcode remains available for Swift scripts. For example, with the standalone Swift toolchain installed, use the following.

```sh
llvm_dir="$HOME/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin"
ARM_LD="$llvm_dir/ld.lld" ARM_OBJCOPY="$llvm_dir/llvm-objcopy" LLVM_NM="$llvm_dir/llvm-nm" make release-pages
```

## Verify the candidate

Run the following on the same source revision before committing release outputs.

```sh
make guide-pages
python3 tools/pages_release.py
git status --short
```

The verifier reads `web/dist/patcher`. Check that all four public entries belong to this build and that Unwritten is absent. If a prior local preview left extra files, isolate those outputs and rebuild the guide. Never hand-edit the manifest, hashes or receipt to pass verification.

For a release commit, stage only the generated paths below. Inspect additions and deletions. Keep the receipt and manifest in the same final commit even if some regenerated chunks are byte-identical.

```sh
git add -A -- .github/pages-release.json web/public/patcher/manifest.json web/public/patcher/standard
git diff --cached --stat
git diff --cached -- .github/pages-release.json web/public/patcher/manifest.json
```

## Publish and confirm

Follow the repository PR and verification rules. If `python3 tools/pages_release.py` reports a stale release on the updated branch, rebuild from clean source. Otherwise the change cannot reach a patch, so only repeat verification. The source hash survives a squash merge that preserves file contents.

For an authorized publication, verify the push workflow on `main` deployed the tested artifact. Manual CI runs cannot deploy. Compare the live [manifest](https://unwritten.pokebw.dev/patcher/manifest.json) SHA-256 with `manifestSha256` in the merged receipt. Report the deployed revision and verification result. If the live digest differs, inspect the deployment before claiming success. Retry a transient failure through the original push run only if the release is still current.
